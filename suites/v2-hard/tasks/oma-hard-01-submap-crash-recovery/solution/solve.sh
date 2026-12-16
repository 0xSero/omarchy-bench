#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/store.py
+++ b/store.py
@@ -49,6 +49,7 @@
         # Lock a permanent sibling: writers may replace the data inode.
         with (self.path / ("." + name + ".lock")).open("a+b") as stream:
             fcntl.flock(stream, fcntl.LOCK_EX)
+            self.dispatch_lock_fd = stream.fileno()
             try:
                 yield
             finally:
--- a/capture.py
+++ b/capture.py
@@ -5,7 +5,8 @@
 
 HERE = Path(__file__).parent
 def dispatch(store, kind, value):
-    subprocess.run([HERE/"hyprctl", store.path, "dispatch", kind, value], check=True)
+    subprocess.run([HERE/"hyprctl", store.path, "dispatch", kind, value], check=True,
+                   pass_fds=(store.dispatch_lock_fd,))
 
 def stamp(pid):
     try:
@@ -16,8 +17,14 @@
         return None
 
 def release(store, lease):
-    dispatch(store, "submap", "reset")
+    state = store.read("compositor.json", {})
+    if "SUPER" in state.get("pressed", []):
+        dispatch(store, "modifier", "-SUPER")
+    if state.get("submap", "reset") != "reset":
+        dispatch(store, "submap", "reset")
     store.write("lease.json", None)
 
 def monitor(store, lease):
-    pass
+    subprocess.Popen([sys.executable, HERE/"watch.py", store.path, lease["token"]],
+                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
+                     stderr=subprocess.DEVNULL, start_new_session=True)
--- a/watch.py
+++ b/watch.py
@@ -9,7 +9,7 @@
     while True:
         with store.lock():
             lease = store.read("lease.json", None)
-            if lease is None:
+            if lease is None or lease["token"] != token:
                 return
             if stamp(lease["pid"]) != lease["birth"]:
                 release(store, lease)
--- a/service.py
+++ b/service.py
@@ -12,15 +12,19 @@
     with store.lock():
         lease = store.read("lease.json", None)
         if op == "close":
-            if lease is None:
+            if lease is None or lease["session"] != label:
                 return False
             release(store, lease)
             return True
         if op != "toggle":
             raise ValueError("unknown capture action")
+        if lease is not None:
+            if stamp(lease["pid"]) == lease["birth"]:
+                raise ValueError("capture busy")
+            release(store, lease)
         lease = dict(session=label, pid=os.getpid(), birth=stamp(os.getpid()), token=uuid.uuid4().hex)
+        monitor(store, lease)
         store.write("lease.json", lease)
-        monitor(store, lease)
         dispatch(store, "submap", "cast")
         dispatch(store, "modifier", "+SUPER")
     while store.read("lease.json", None) == lease:
REPAIR
