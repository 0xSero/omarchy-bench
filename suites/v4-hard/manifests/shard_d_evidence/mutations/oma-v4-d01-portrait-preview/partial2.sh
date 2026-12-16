#!/usr/bin/env bash
# Recognize conventional 90 and 270 degree rotation but miss mirrored quarter-turns.
set -euo pipefail
cd /home/omarchy/project
git apply --whitespace=nowarn - <<'PARTIAL_REPAIR'
--- a/Model.js
+++ b/Model.js
@@ -271,7 +271,7 @@
   return dot > 0 ? file.slice(0, dot) : file
 }
 
-// Width of the workspace miniature, in unscaled px.
+// Longest side of the workspace miniature, in unscaled px.
 function previewWidth(size) {
   if (size === "small") return 260
   if (size === "large") return 520
@@ -279,20 +279,31 @@
 }
 
 // Usable area of a monitor in logical layout coordinates, i.e. without the
-// space reserved by bars. `monitor`: { x, y, width, height, scale, reserved }
+// space reserved by bars. `monitor`: { x, y, width, height, scale, transform, reserved }
 // where width/height are physical pixels and reserved is [l, t, r, b].
 function monitorArea(monitor) {
   if (!monitor || !monitor.width || !monitor.height) return null
   var scale = monitor.scale > 0 ? monitor.scale : 1
   var r = monitor.reserved && monitor.reserved.length === 4 ? monitor.reserved : [0, 0, 0, 0]
-  var w = monitor.width / scale
-  var h = monitor.height / scale
+  // Hyprland reports the unrotated mode. Odd Wayland transforms (including
+  // flipped rotations) swap its axes; positions and reserved are already logical.
+  var rotated = monitor.transform === 1 || monitor.transform === 3
+  var w = (rotated ? monitor.height : monitor.width) / scale
+  var h = (rotated ? monitor.width : monitor.height) / scale
   return {
     x: (monitor.x || 0) + r[0],
     y: (monitor.y || 0) + r[1],
     width: Math.max(1, w - r[0] - r[2]),
     height: Math.max(1, h - r[1] - r[3])
   }
+}
+
+// Fit the entire workspace without stretching it or cropping the lower windows.
+function previewDimensions(area, desiredExtent, maxWidth, maxHeight) {
+  var ratio = area && area.width > 0 && area.height > 0 ? area.height / area.width : 9 / 16
+  var desiredWidth = desiredExtent / Math.max(1, ratio)
+  var width = Math.max(1, Math.min(desiredWidth, maxWidth, maxHeight / ratio))
+  return { width: width, height: width * ratio }
 }
 
 // Places windows inside a width x height miniature of `area`, where they
@@ -393,7 +404,7 @@
     DEFAULTS: DEFAULTS, resolveSettings: resolveSettings, showsApps: showsApps,
     densityMetrics: densityMetrics, normalizeAddress: normalizeAddress,
     agentStates: agentStates, parsePids: parsePids,
-    previewWidth: previewWidth, monitorArea: monitorArea, previewLayout: previewLayout, durationFor: durationFor,
+    previewWidth: previewWidth, previewDimensions: previewDimensions, monitorArea: monitorArea, previewLayout: previewLayout, durationFor: durationFor,
     workspaceIds: workspaceIds, workspaceLabel: workspaceLabel, appKey: appKey,
     sortWindows: sortWindows, iconItems: iconItems, truncate: truncate,
     focusedLabel: focusedLabel, webAppHost: webAppHost, appIdCandidates: appIdCandidates, iconPathScore: iconPathScore,
--- a/Spaces.qml
+++ b/Spaces.qml
@@ -228,6 +228,7 @@
       var mon = ws.monitor
       var area = mon ? Model.monitorArea({
         x: mon.x, y: mon.y, width: mon.width, height: mon.height, scale: mon.scale,
+        transform: mon.lastIpcObject ? mon.lastIpcObject.transform : 0,
         reserved: mon.lastIpcObject ? mon.lastIpcObject.reserved : null
       }) : null
       map[ws.id] = { id: ws.id, windows: Model.sortWindows(windows), area: area }
@@ -1033,10 +1034,17 @@
 
     readonly property var workspace: root.workspaceMap[root.previewWorkspaceId] || null
     readonly property var area: workspace ? workspace.area : null
-    readonly property real mapWidth: Style.space(Model.previewWidth(root.cfg.previewSize))
-    readonly property real mapHeight: area ? Math.round(mapWidth * area.height / area.width) : Math.round(mapWidth * 9 / 16)
-
-    contentWidth: preview.fittedContentWidth(mapWidth + padding * 2 + Style.space(4))
+    readonly property real desiredMapWidth: Style.space(Model.previewWidth(root.cfg.previewSize))
+    readonly property real horizontalInset: padding * 2 + Style.space(4)
+    readonly property real chromeHeight: previewHeader.implicitHeight + previewFooter.implicitHeight
+      + previewColumn.spacing * 2 + verticalContentInset
+    readonly property var mapSize: Model.previewDimensions(area, desiredMapWidth,
+      availableCardWidth > 0 ? Math.max(1, availableCardWidth - horizontalInset) : desiredMapWidth,
+      availableCardHeight > 0 ? Math.max(1, availableCardHeight - chromeHeight) : Infinity)
+    readonly property real mapWidth: mapSize.width
+    readonly property real mapHeight: mapSize.height
+
+    contentWidth: preview.fittedContentWidth(mapWidth + horizontalInset)
     contentHeight: preview.fittedContentHeight(previewColumn.implicitHeight)
 
     onContainsMouseChanged: {
@@ -1061,18 +1069,22 @@
       Behavior on scale { enabled: root.dur > 0; NumberAnimation { duration: root.dur; easing.type: Easing.OutCubic } }
 
       Item {
+        id: previewHeader
         width: preview.mapWidth
         implicitHeight: Math.max(previewTitle.implicitHeight, previewCount.implicitHeight)
 
         Text {
           id: previewTitle
           anchors.left: parent.left
+          anchors.right: previewCount.left
+          anchors.rightMargin: Style.space(8)
           anchors.verticalCenter: parent.verticalCenter
           text: "Workspace " + (root.previewWorkspaceId === 10 ? "0" : root.previewWorkspaceId)
           color: root.fg
           font.family: root.fontFamily
           font.pixelSize: Style.font.body
           font.bold: true
+          elide: Text.ElideRight
         }
 
         Text {
PARTIAL_REPAIR
