#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/process_table.py
+++ b/process_table.py
@@ -2,7 +2,7 @@
     return sum(row["fds"] for row in rows)
 
 def spawn(rows, ids, generation):
-    retained = [row for row in rows if row.get("role") != "wrapper"]
+    retained = [row for row in rows if row.get("owner") != "shell"]
     for index,name in enumerate(ids):
         group = f"shell-{generation}-{index}"
         for role, fds in [("wrapper",1),("reader",2)]:
@@ -12,6 +12,6 @@
 def provision(store, ids, generation):
     current = store.read("processes.json", [])
     future = spawn(current, ids, generation)
-    store.write("processes.json", future)
     if allocated(future) > store.read("capacity.json", 256):
         raise ValueError("no watch descriptors available")
+    store.write("processes.json", future)
--- a/boot.py
+++ b/boot.py
@@ -8,12 +8,16 @@
         return "idle", []
     ready = [name for name,delay in state["delays"].items()
              if now >= state["start"] + delay]
-    phase = "ready" if ready or not state["delays"] else "booting"
+    phase = "ready" if len(ready) == len(state["delays"]) else "booting"
     return phase, ready
 
 def publish(store, state, now):
     phase, ready = present(state,now)
     lock = store.path / "ready.lock"
-    if phase == "ready" and not lock.exists():
-        store.write_bytes("ready.lock", str(state["generation"]).encode())
+    if phase == "ready":
+        token = str(state["generation"]).encode()
+        if not lock.exists() or lock.read_bytes() != token:
+            store.write_bytes("ready.lock", token)
+    else:
+        lock.unlink(missing_ok=True)
     return dict(phase=phase, generation=state["generation"], ready=ready)
--- a/service.py
+++ b/service.py
@@ -6,11 +6,10 @@
 def handle(store, request):
     now = integer(request,"now")
     op = request["op"]
-    with nullcontext():
+    with store.lock():
         state = store.read("supervisor.json", initial())
         if op == "reload":
-            if state["queued"] is None:
-                state["queued"] = now
+            state["queued"] = now
         elif op == "tick":
             queued = state["queued"]
             if queued is not None and now >= queued + 50:
REPAIR
