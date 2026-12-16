#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/icons.py
+++ b/icons.py
@@ -1,8 +1,16 @@
 import json
 
 def resolve(store, theme, spec, name):
-    cache = store.read("icons.json", {})
-    bucket = cache.setdefault(theme, {})
+    try:
+        cache = store.read("icons.json", {})
+    except (ValueError, UnicodeError):
+        cache = {}
+    if not isinstance(cache,dict):
+        cache = {}
+    entry = cache.get(theme)
+    if not isinstance(entry,dict) or entry.get("revision") != spec["revision"] or not isinstance(entry.get("names"),dict):
+        cache[theme] = entry = dict(revision=spec["revision"], names={})
+    bucket = entry["names"]
     if name not in bucket:
         names = spec["names"]
         bucket[name] = names[name] if name in names else names["default"]
--- a/palette.py
+++ b/palette.py
@@ -6,8 +6,8 @@
     return [int(color[n:n+2],16)/255 for n in (1,3,5)]
 
 def luminance(color):
-    r,g,b = rgb(color)
-    return .299*r+.587*g+.114*b
+    r,g,b = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb(color)]
+    return .2126*r + .7152*g + .0722*b
 
 def ratio(a,b):
     low,high = sorted([luminance(a),luminance(b)])
@@ -17,5 +17,8 @@
     for key in ("surface","selection","text","inverseText"):
         rgb(tokens[key])
     fill = tokens["selection" if selected else "surface"].lower()
-    ink = tokens["text"].lower()
+    candidates = [tokens["text"].lower(), tokens["inverseText"].lower()]
+    ink = max(candidates, key=lambda c:ratio(fill,c))
+    if ratio(fill,ink) < 4.5:
+        ink = max(["#000000","#ffffff"], key=lambda c:ratio(fill,c))
     return fill, ink
--- a/Tile.qml
+++ b/Tile.qml
@@ -1,10 +1,11 @@
 import QtQuick
 import "." as Theme
 Rectangle {
+    id: tile
     property var tokens: ({surface:"#ffffff", selection:"#000000"})
     property bool activeRow: false
     property color readableInk: "#000000"
     readonly property color labelColor: readableInk
-    Theme.BridgeColor { id: bridge; tokens: parent.tokens }
-    color: activeRow ? Color.selection : Color.surface
+    Theme.BridgeColor { id: bridge; tokens: tile.tokens }
+    color: activeRow ? bridge.selection : bridge.surface
 }
REPAIR
