#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/artifacts.py
+++ b/artifacts.py
@@ -2,7 +2,7 @@
 import json
 
 HEADER = b"# lock-explorer\n"
-PATHS = ("plymouth/theme.conf", "lock/theme.conf", "limine/drop-ins/90-lock.conf",
+PATHS = ("splash/theme.conf", "lock/theme.conf", "limine/drop-ins/90-lock.conf",
          "limine/entries/lock.conf")
 LEGACY = "plymouth/lock-explorer.conf"
 
--- a/journal.py
+++ b/journal.py
@@ -11,6 +11,9 @@
 
 def recover(store):
     if (store.path/"transaction.json").exists():
+        snapshot = store.read("transaction.json", {})
+        for name, saved in snapshot.items():
+            restore(store,name,saved)
         clear(store)
 
 def boundary(request, index):
--- a/service.py
+++ b/service.py
@@ -7,23 +7,29 @@
     op = request["op"]
     if op not in ("apply","uninstall","status"):
         raise ValueError("unknown lock theme action")
-    with nullcontext():
+    with store.lock():
         recover(store)
         previous = store.read("install.json", None)
         if op == "status":
             return previous["theme"] if previous else None
         theme = text(request,"theme") if op == "apply" else None
-        begin(store, [*PATHS,LEGACY,"install.json"])
-        originals = capture(store, PATHS)
+        begin(store, [*PATHS,LEGACY,"install.json","restored.json"])
+        originals = previous["originals"] if previous else capture(store, PATHS)
         for index,name in enumerate(PATHS,1):
             if op == "apply":
                 store.write_bytes(name, render(theme))
-            elif previous and index <= 2:
+            elif previous and name in previous["originals"]:
                 restore(store,name, previous["originals"][name])
+            elif owned(store,name) and capture(store,[name])[name] != store.read("restored.json",{}).get(name):
+                (store.path/name).unlink()
             boundary(request,index)
         if op == "apply":
             store.write("install.json",dict(theme=theme,originals=originals))
         else:
+            if previous:
+                store.write("restored.json",previous["originals"])
+            if owned(store,LEGACY):
+                (store.path/LEGACY).unlink()
             (store.path/"install.json").unlink(missing_ok=True)
         clear(store)
         return theme if theme is not None else True
REPAIR
