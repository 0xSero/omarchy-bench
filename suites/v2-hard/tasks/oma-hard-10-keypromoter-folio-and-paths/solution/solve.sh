#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/targets.py
+++ b/targets.py
@@ -4,7 +4,12 @@
 def folder(value, home):
     if value.startswith("file://"):
         uri = urlsplit(value)
+        if uri.netloc not in ("","localhost"):
+            return ("remote", value)
         value = uri.path
+    value = unquote(value)
+    if value.startswith("$HOME/"):
+        value = home + value[5:]
     if value.startswith("~/"):
         value = home + value[1:]
     return posixpath.normpath(value)
@@ -12,8 +17,10 @@
 def target(argv, home):
     if not isinstance(argv,list) or not argv or not all(isinstance(s,str) for s in argv):
         raise ValueError("invalid launcher argument vector")
-    if len(argv)==2 and argv[0]=="folio":
+    if len(argv)==2 and argv[0] in ("folio","omarchy-launch-files"):
         return ("folder",folder(argv[1],home))
-    if len(argv)==2 and argv[0]=="gtk-launch":
-        return ("desktop",argv[1])
+    if len(argv)==2 and argv[0] in ("gtk-launch","omarchy-launch-app"):
+        return ("desktop",argv[1].removesuffix(".desktop"))
+    if len(argv)==3 and argv[:2]==["gio","launch"] and argv[2].endswith(".desktop"):
+        return ("desktop",posixpath.basename(argv[2]).removesuffix(".desktop"))
     return ("argv",tuple(argv))
--- a/hints.py
+++ b/hints.py
@@ -1,7 +1,8 @@
 from targets import target
 
 def related(a,b):
-    return a == b
+    n = min(len(a),len(b))
+    return a[:n] == b[:n]
 
 def match(bindings, argv, home):
     wanted = target(argv,home)
--- a/usage.py
+++ b/usage.py
@@ -19,9 +19,27 @@
         state = json.loads(raw)
         if not valid(state):
             raise ValueError("invalid usage database")
+        try:
+            backup = store.read("usage.good.json", None)
+        except (ValueError, UnicodeError):
+            backup = None
+        if backup != state:
+            store.write("usage.good.json",state)
         return state
     except (ValueError,UnicodeError):
-        return empty()
+        digest = hashlib.sha256(raw).hexdigest()
+        archive = store.path / ("usage.corrupt."+digest)
+        if not archive.exists():
+            store.write_bytes(archive.name,raw)
+        try:
+            restored = store.read("usage.good.json",empty())
+        except (ValueError,UnicodeError):
+            restored = empty()
+        if not valid(restored):
+            restored = empty()
+        store.write("usage.json",restored)
+        return restored
 
 def save(store, state):
     store.write("usage.json",state)
+    store.write("usage.good.json",state)
--- a/service.py
+++ b/service.py
@@ -7,7 +7,7 @@
     op = request["op"]
     if op not in ("hint","stats","record"):
         raise ValueError("unknown promoter action")
-    with nullcontext():
+    with store.lock():
         if op == "stats":
             return load(store)["counts"]
         bindings = store.read("bindings.json", [])
@@ -16,6 +16,8 @@
         if op == "record":
             event = text(request,"event")
             state = load(store)
+            if event in state["seen"]:
+                return result
             for name in result["matches"]:
                 state["counts"][name] = state["counts"].get(name,0)+1
             state["seen"].append(event)
REPAIR
