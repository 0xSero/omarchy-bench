#!/bin/bash
set -eu
cd /home/omarchy/omapager-bsp-tiling-solver
git apply --whitespace=nowarn - <<'REPAIR'
--- a/geometry.py
+++ b/geometry.py
@@ -21,7 +21,7 @@
     def place(self, local):
         w = min(local.w, self.w)
         h = min(local.h, self.h)
-        x = max(0, min(self.w - 1, local.x))
+        x = max(0, min(self.w - w, local.x))
         y = max(0, min(self.h - h, local.y))
         return Rect(self.x + x, self.y + y, w, h)
 
--- a/scene.py
+++ b/scene.py
@@ -27,7 +27,7 @@
         if name in result or scale <= 0:
             raise ValueError("invalid monitor")
         result[name] = Rect(
-            m["x"], m["y"], round(m["width"] / scale), round(m["height"] / scale)
+            m["x"], m["y"], int(m["width"] // scale), int(m["height"] // scale)
         )
     if not result:
         raise ValueError("no live monitors")
--- a/layout.py
+++ b/layout.py
@@ -1,16 +1,13 @@
 def tile(bounds, items, outer, inner):
     if not items:
         return {}
-    bounds = bounds.inset(outer)
-
-    def divide(box, group):
-        if len(group) == 1:
-            return {group[0].id: box}
-        a, b = box.split(inner)
-        midpoint = (len(group) + 1) // 2
-        return divide(a, group[:midpoint]) | divide(b, group[midpoint:])
-
-    return divide(bounds, items)
+    remaining = bounds.inset(outer)
+    result = {}
+    for item in items[:-1]:
+        first, remaining = remaining.split(inner)
+        result[item.id] = first
+    result[items[-1].id] = remaining
+    return result
 
 
 def workspace(bounds, items, outer, inner):
--- a/topology.py
+++ b/topology.py
@@ -4,7 +4,7 @@
 
 def solve(scene):
     screens = monitors(scene["monitors"])
-    primary = sorted(screens)[0]
+    primary = next(iter(screens))
     owners = {
         ws: (m if m in screens else primary) for ws, m in scene["workspaces"].items()
     }
REPAIR
