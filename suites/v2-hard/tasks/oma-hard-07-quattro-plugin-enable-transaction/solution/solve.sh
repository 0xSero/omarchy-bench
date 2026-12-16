#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/registry.py
+++ b/registry.py
@@ -7,6 +7,8 @@
     folder = Path(catalog[widget])
     if not folder.is_absolute():
         folder = store.path / folder
+    if subprocess.run(["omarchy-plugin-validate", folder], capture_output=True).returncode:
+        raise ValueError("plugin validation failed")
     data = json.loads((folder/"manifest.json").read_bytes())
     if data["id"] != widget or "bar-widget" not in data["kinds"]:
         raise ValueError("not a registered bar widget")
--- a/placement.py
+++ b/placement.py
@@ -5,6 +5,16 @@
     sections = config["sections"]
     if not isinstance(enabled,list) or not isinstance(sections,dict):
         raise ValueError("invalid shell config")
+    if len(set(enabled)) != len(enabled) or set(sections) - set(SECTIONS):
+        raise ValueError("duplicate registration or unknown section")
+    placed = set()
+    for ids in sections.values():
+        if not isinstance(ids,list):
+            raise ValueError("invalid placement list")
+        for widget in ids:
+            if widget not in enabled or widget in placed:
+                raise ValueError("invalid placement")
+            placed.add(widget)
     result = {key:list(sections.get(key, [])) for key in SECTIONS}
     return result
 
@@ -12,5 +22,6 @@
     return next((s for s,ids in sections.items() if widget in ids), None)
 
 def mount(config, widget, target):
-    config["enabled"].append(widget)
+    if widget not in config["enabled"]:
+        config["enabled"].append(widget)
     config["sections"].setdefault(target, []).append(widget)
--- a/service.py
+++ b/service.py
@@ -7,17 +7,25 @@
     op = request["op"]
     if op not in ("compile","enable"):
         raise ValueError("unrecognized registry action")
-    with nullcontext():
+    with store.lock():
         config = store.read("shell.json", {"enabled":[],"sections":{}})
         sections = snapshot(config)
         if op == "compile":
+            for widget in config["enabled"]:
+                if location(sections, widget) is None:
+                    target = default_section(manifest(store, widget))
+                    sections[target].append(widget)
             return sections
         widget = text(request,"id")
         data = manifest(store, widget)
         target = request.get("section", default_section(data))
         old = location(sections, widget)
-        if widget in config["enabled"]:
+        if target not in SECTIONS or (old and "section" in request and target != old):
+            raise ValueError("invalid or conflicting placement")
+        if old is not None:
             return old
+        if (store.path/"reject-commit").exists():
+            raise OSError("commit rejected")
         mount(config,widget,target)
         store.write("shell.json", config)
         return target
REPAIR
