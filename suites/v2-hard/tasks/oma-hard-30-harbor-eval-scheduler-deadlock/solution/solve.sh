#!/bin/bash
set -eu
cd /home/omarchy/harbor-eval-scheduler-deadlock
git apply --whitespace=nowarn - <<'REPAIR'
--- a/ledger.py
+++ b/ledger.py
@@ -20,7 +20,7 @@
             self.done[key] = r
         if last < len(raw):
             with path.open("r+b") as f:
-                f.truncate(len(raw))
+                f.truncate(last)
 
     def record(self, t, status):
         row = dict(
@@ -43,9 +43,7 @@
         result = {}
         for split in ("dev", "holdout"):
             rows = [
-                r
-                for k, r in self.done.items()
-                if k in trials and (split == "dev" or r["split"] == split)
+                r for k, r in self.done.items() if k in trials and r["split"] == split
             ]
             total = len(rows)
             passed = sum(r["reward"] for r in rows)
--- a/workers.py
+++ b/workers.py
@@ -38,14 +38,11 @@
                     return
                 self.stopped.wait(0.01)
         finally:
-            if not self.stopped.is_set():
-                self.leases.release(proc, path)
+            self.leases.release(proc, path)
             self.deactivate(t.key)
 
     def timeout(self, t):
-        with self.guard:
-            if t.key in self.active:
-                self.ledger.record(t, "timeout")
+        self.ledger.record(t, "timeout")
 
     def run(self, trials, n):
         with ThreadPoolExecutor(n) as pool:
--- a/runner.py
+++ b/runner.py
@@ -17,9 +17,7 @@
         leases.recover()
         stopped = threading.Event()
         signal.signal(signal.SIGTERM, lambda *_: stopped.set())
-        queue = [
-            t for k, t in trials.items() if t.id not in {d[1] for d in ledger.done}
-        ]
+        queue = [t for k, t in trials.items() if k not in ledger.done]
         Workers(leases, ledger, stopped).run(queue, args.workers)
         if stopped.is_set():
             return 130
REPAIR
