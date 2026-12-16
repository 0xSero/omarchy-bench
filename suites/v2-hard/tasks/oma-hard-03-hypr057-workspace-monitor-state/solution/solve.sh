#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/projection.py
+++ b/projection.py
@@ -5,7 +5,9 @@
             continue
         name = item.get("name")
         ident = item.get("id")
-        if type(ident) is int:
+        if isinstance(name,str) and name.startswith("special:") and name[8:]:
+            label = name
+        elif type(ident) is int and ident >= 0:
             label = str(ident)
         else:
             continue
@@ -18,10 +20,9 @@
     modes = event.get("modes", [])
     preferred = event.get("preferred")
     if not event["connected"]:
-        prefs.pop(name, None)
         return None
-    if name not in prefs:
-        prefs[name] = preferred if preferred in modes else "800x600"
-    if prefs[name] in modes:
+    if preferred in modes and preferred != "800x600":
+        prefs[name] = preferred
+    if prefs.get(name) in modes:
         return prefs[name]
-    return next(iter(modes), "800x600")
+    return next((mode for mode in modes if mode != "800x600"), "800x600")
--- a/feed.py
+++ b/feed.py
@@ -18,12 +18,14 @@
                 raise ValueError("invalid mode inventory")
         elif not isinstance(event.get("items"),list):
             raise ValueError("invalid workspace inventory")
-        events[str(seq)] = event
+        events.setdefault(str(seq), event)
 
 def replay(events):
     state = {"seq":0, "workspaces":[], "outputs":{}}
     prefs = {}
-    for key in sorted(events):
+    for key in sorted(events, key=int):
+        if int(key) != state["seq"] + 1:
+            break
         event = events[key]
         if event["kind"] == "monitor":
             state["outputs"][event["name"]] = output(event, prefs)
--- a/service.py
+++ b/service.py
@@ -6,7 +6,9 @@
         raise ValueError("unknown station action")
     with store.lock():
         if op == "view":
-            return store.read("view.json", replay({}))
+            view = replay(store.read("events.json", {}))
+            store.write("view.json", view)
+            return view
         feed = store.read("events.json", {})
         append(feed, request["events"])
         view = replay(feed)
REPAIR
