#!/bin/bash
set -euo pipefail
cd /home/omarchy/checkout
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/bin/omarchy-cmd-run b/bin/omarchy-cmd-run
index 10a508522ebc..ce1097f5d84c 100755
--- a/bin/omarchy-cmd-run
+++ b/bin/omarchy-cmd-run
@@ -6,11 +6,10 @@
 
 """Run a command inside a headless PTY and lazily attach a terminal if needed.
 
-If the command exits 0 without writing anything to stdout/stderr/tty, no
-terminal is ever opened. As soon as any byte is written (output, errors, a
-sudo password prompt, a gum picker) or the command exits non-zero, a floating
-terminal is launched and attached to the live PTY, replaying buffered output
-and holding the window open with omarchy-show-done once the command finishes.
+A successful command that writes only OSC 3008 metadata leaves the terminal
+closed. Other output (including errors, sudo prompts, and gum pickers) or a
+non-zero exit opens a floating terminal that attaches to the live PTY, replays
+buffered output, and runs omarchy-show-done after the command finishes.
 """
 
 from __future__ import annotations
@@ -42,6 +41,11 @@ RESIZE_STRUCT = struct.Struct("!HHHH")
 EXIT_STRUCT = struct.Struct("!iB")
 
 ALT_SCREEN_SEQ = (b"\x1b[?1049h", b"\x1b[?1047h", b"\x1b[?47h")
+OSC_3008_PREFIX = b"\x1b]3008;"
+# Match one bounded metadata sequence or an incomplete sequence at the end.
+OSC_3008_RE = re.compile(
+    re.escape(OSC_3008_PREFIX) + rb"[^\x00-\x1f\x7f]{0,4096}(?:(\x1b\\|\x07)|\x1b?\Z)"
+)
 MAX_PREATTACH_BUFFER = 4 * 1024 * 1024
 MAX_CLIENT_OUT_BUFFER = 256 * 1024
 CLIENT_OUT_LOW_WATER = 128 * 1024
@@ -70,6 +74,29 @@ class FrameDecoder:
         return frames
 
 
+class OutputDetector:
+    """Ignore complete OSC 3008 metadata from PAM without changing terminal replay."""
+
+    def __init__(self) -> None:
+        self.pending = b""
+
+    def feed(self, chunk: bytes) -> bool:
+        data = self.pending + chunk
+        self.pending = b""
+        offset = 0
+        while offset < len(data):
+            match = OSC_3008_RE.match(data, offset)
+            if match and match[1]:
+                offset = match.end()
+                continue
+            tail = data[offset:]
+            if match or OSC_3008_PREFIX.startswith(tail):
+                self.pending = tail
+                return False
+            return True
+        return False
+
+
 def load_gum_theme_env(env: dict[str, str]) -> None:
     """Mirror omarchy-restart-gum without spawning bash/awk."""
     home = env.get("HOME") or os.path.expanduser("~")
@@ -227,6 +254,7 @@ def run_supervisor(cmd: list[str], title: str) -> int:
     server_sock: socket.socket | None = None
     client_sock: socket.socket | None = None
     decoder = FrameDecoder()
+    output_detector = OutputDetector()
 
     replay_buf = bytearray()
     client_out = bytearray()
@@ -322,7 +350,8 @@ def run_supervisor(cmd: list[str], title: str) -> int:
             replay_buf.extend(chunk)
             if len(replay_buf) > MAX_PREATTACH_BUFFER:
                 del replay_buf[: len(replay_buf) - MAX_PREATTACH_BUFFER]
-            open_terminal()
+            if not terminal_opened and output_detector.feed(chunk):
+                open_terminal()
 
     def queue_exit_if_ready() -> None:
         nonlocal exit_sent
@@ -350,7 +379,7 @@ def run_supervisor(cmd: list[str], title: str) -> int:
                 queue_output(tail)
             if eof:
                 close_master()
-        if child_exit_code != 0:
+        if child_exit_code != 0 or (not terminal_opened and output_detector.pending):
             open_terminal()
         queue_exit_if_ready()
 
@@ -390,6 +419,8 @@ def run_supervisor(cmd: list[str], title: str) -> int:
                             queue_output(chunk)
                         if eof and master_open:
                             close_master()
+                            if not terminal_opened and output_detector.pending:
+                                open_terminal()
                     if (mask & selectors.EVENT_WRITE) and master_open and master_out:
                         try:
                             written = os.write(master_fd, master_out)
diff --git a/test/shell.d/cmd-run-test.sh b/test/shell.d/cmd-run-test.sh
index dcc01f0d558a..0fe6c4fd8224 100755
--- a/test/shell.d/cmd-run-test.sh
+++ b/test/shell.d/cmd-run-test.sh
@@ -254,7 +254,50 @@ grep -Fq "END_BURST" "$tmp/term.out" || fail "heavy burst completes without drop
 [[ $(<"$tmp/done.log") == "0" ]] || fail "heavy burst finishes cleanly" "$(<"$tmp/done.log")"
 pass "heavy output holds the writer back when the terminal falls behind and delivers all output once resumed"
 
-# 8. No stale socket directories left behind in XDG_RUNTIME_DIR.
+# 8. Invisible OSC 3008 session-context sequences (such as pam_systemd on
+# passwordless sudo) do not open a terminal on their own, even split across writes,
+# while real output, non-zero exit, or unterminated escapes still do.
+reset_logs
+run_cmd python3 -c '
+import os, time
+parts = [
+    b"\x1b]3008;start=abc123;comm=sudo;type=session",
+    b"\x1b\\",
+    b"\x1b]3008;end=abc123\x1b\\",
+    b"\x1b]3008;start=def456;type=session\x07",
+    b"\x1b]3008;end=def456\x07",
+]
+for part in parts:
+    os.write(1, part)
+    time.sleep(0.01)
+
+# The body limit excludes both bytes of the string terminator, even when split.
+body = b"start=" + b"x" * (4096 - len(b"start="))
+os.write(1, b"\x1b]3008;" + body + b"\x1b")
+time.sleep(0.2)
+os.write(1, b"\\")
+'
+[[ ! -s $tmp/term.log ]] || fail "OSC 3008 metadata alone must not open a terminal" "$(<"$tmp/term.log")"
+[[ ! -s $tmp/done.log ]] || fail "OSC 3008 metadata alone must not run omarchy-show-done" "$(<"$tmp/done.log")"
+
+reset_logs
+run_cmd bash -c 'printf "\033]3008;start=abc;comm=sudo\033\\after-osc\n\033]3008;end=abc\033\\"'
+[[ -s $tmp/term.log ]] || fail "visible output after OSC 3008 opens a terminal"
+grep -Fq "after-osc" "$tmp/term.out" || fail "output after OSC 3008 is replayed" "$(<"$tmp/term.out")"
+
+reset_logs
+status=0
+run_cmd bash -c 'printf "\033]3008;start=abc;comm=sudo\033\\\033]3008;end=abc\033\\"; exit 3' || status=$?
+(( status == 3 )) || fail "exit code after OSC 3008 is propagated" "got $status"
+[[ -s $tmp/term.log ]] || fail "non-zero exit after OSC 3008 opens a terminal"
+[[ $(<"$tmp/done.log") == "3" ]] || fail "omarchy-show-done receives failure exit code after OSC 3008" "$(<"$tmp/done.log")"
+
+reset_logs
+run_cmd bash -c 'printf "\033]3008;start=unterminated"'
+[[ -s $tmp/term.log ]] || fail "unterminated OSC 3008 opens a terminal"
+pass "OSC 3008 session metadata stays silent while real output, failures, and truncated escapes still open a terminal"
+
+# 9. No stale socket directories left behind in XDG_RUNTIME_DIR.
 leftover=$(find "$runtime_dir" -mindepth 1 -maxdepth 1)
 [[ -z $leftover ]] || fail "runtime socket directory cleaned up" "$leftover"
 pass "temporary socket directories are cleaned up"
UPSTREAM_PATCH
