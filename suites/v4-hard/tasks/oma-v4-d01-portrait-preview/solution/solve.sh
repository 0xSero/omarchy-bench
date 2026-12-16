#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/project
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/Model.js b/Model.js
index dc69c49..20ea3a0 100644
--- a/Model.js
+++ b/Model.js
@@ -271,7 +271,7 @@ function iconNameFromPath(path) {
   return dot > 0 ? file.slice(0, dot) : file
 }
 
-// Width of the workspace miniature, in unscaled px.
+// Longest side of the workspace miniature, in unscaled px.
 function previewWidth(size) {
   if (size === "small") return 260
   if (size === "large") return 520
@@ -279,14 +279,17 @@ function previewWidth(size) {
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
+  var rotated = (monitor.transform || 0) % 2 === 1
+  var w = (rotated ? monitor.height : monitor.width) / scale
+  var h = (rotated ? monitor.width : monitor.height) / scale
   return {
     x: (monitor.x || 0) + r[0],
     y: (monitor.y || 0) + r[1],
@@ -295,6 +298,14 @@ function monitorArea(monitor) {
   }
 }
 
+// Fit the entire workspace without stretching it or cropping the lower windows.
+function previewDimensions(area, desiredExtent, maxWidth, maxHeight) {
+  var ratio = area && area.width > 0 && area.height > 0 ? area.height / area.width : 9 / 16
+  var desiredWidth = desiredExtent / Math.max(1, ratio)
+  var width = Math.max(1, Math.min(desiredWidth, maxWidth, maxHeight / ratio))
+  return { width: width, height: width * ratio }
+}
+
 // Places windows inside a width x height miniature of `area`, where they
 // really are on screen. Floating windows come last so they draw on top.
 // Windows without a known position are laid out in an even grid instead.
@@ -393,7 +404,7 @@ if (typeof module !== "undefined") {
     DEFAULTS: DEFAULTS, resolveSettings: resolveSettings, showsApps: showsApps,
     densityMetrics: densityMetrics, normalizeAddress: normalizeAddress,
     agentStates: agentStates, parsePids: parsePids,
-    previewWidth: previewWidth, monitorArea: monitorArea, previewLayout: previewLayout, durationFor: durationFor,
+    previewWidth: previewWidth, previewDimensions: previewDimensions, monitorArea: monitorArea, previewLayout: previewLayout, durationFor: durationFor,
     workspaceIds: workspaceIds, workspaceLabel: workspaceLabel, appKey: appKey,
     sortWindows: sortWindows, iconItems: iconItems, truncate: truncate,
     focusedLabel: focusedLabel, webAppHost: webAppHost, appIdCandidates: appIdCandidates, iconPathScore: iconPathScore,
diff --git a/README.md b/README.md
index 5444f05..4be7398 100644
--- a/README.md
+++ b/README.md
@@ -12,6 +12,8 @@ Spaces is a workspace switcher for the [Omarchy](https://omarchy.org) bar. Each
 
 Hover another workspace to see it live, laid out the way it is on screen. Click a window in the preview to jump to it.
 
+Previews follow the monitor's orientation, including portrait displays, and shrink to fit the available screen space while keeping the full workspace visible. The size setting controls the longest side, so portrait and landscape previews have a comparable size.
+
 <p align="center">
   <img src=".github/assets/film-preview.png" width="100%" alt="Hovering workspace 2 opens a live preview with omarchy.org and Neovim side by side" />
 </p>
diff --git a/Spaces.qml b/Spaces.qml
index 31a848b..eb3a476 100644
--- a/Spaces.qml
+++ b/Spaces.qml
@@ -228,6 +228,7 @@ Panel {
       var mon = ws.monitor
       var area = mon ? Model.monitorArea({
         x: mon.x, y: mon.y, width: mon.width, height: mon.height, scale: mon.scale,
+        transform: mon.lastIpcObject ? mon.lastIpcObject.transform : 0,
         reserved: mon.lastIpcObject ? mon.lastIpcObject.reserved : null
       }) : null
       map[ws.id] = { id: ws.id, windows: Model.sortWindows(windows), area: area }
@@ -1033,10 +1034,17 @@ Panel {
 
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
@@ -1061,18 +1069,22 @@ Panel {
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
diff --git a/tests/model.test.js b/tests/model.test.js
index a9901d1..88a07ef 100644
--- a/tests/model.test.js
+++ b/tests/model.test.js
@@ -132,6 +132,56 @@ test("previewLayout scales real positions and puts floating last", () => {
   assert.deepStrictEqual([out[2].x, out[2].y, out[2].width, out[2].height], [10, 10, 20, 10])
 })
 
+test("monitorArea handles every rotation before scale and logical reservations", () => {
+  for (let transform = 0; transform < 8; transform++) {
+    const area = M.monitorArea({ x: -1200, y: -400, width: 2560, height: 1440,
+      scale: 1.25, transform, reserved: [10, 20, 30, 40] })
+    assert.deepStrictEqual(area, { x: -1190, y: -380,
+      width: (transform % 2 ? 1152 : 2048) - 40,
+      height: (transform % 2 ? 2048 : 1152) - 60 })
+  }
+})
+
+test("portrait preview keeps both stacked windows fully visible", () => {
+  const area = M.monitorArea({ x: -1440, y: -480, width: 2560, height: 1440,
+    transform: 1, scale: 1, reserved: [0, 0, 0, 26] })
+  const size = M.previewDimensions(area, 380, 1000, 900)
+  assert.strictEqual(size.height, 380)
+  assert.ok(size.height > size.width)
+  const windows = [
+    { address: "top", at: [-1440, -480], size: [1440, 1267] },
+    { address: "bottom", at: [-1440, 787], size: [1440, 1267] }
+  ]
+  const out = M.previewLayout(windows, area, size.width, size.height)
+  assert.strictEqual(out[0].height, out[1].height)
+  assert.strictEqual(out[1].y + out[1].height, size.height)
+  assert.strictEqual(out[1].width, size.width)
+})
+
+test("previewDimensions fits portrait workspaces on short or narrow screens", () => {
+  const area = { width: 1440, height: 2534 }
+  for (const bounds of [[1000, 400], [200, 900]]) {
+    const size = M.previewDimensions(area, 520, ...bounds)
+    assert.ok(size.width <= bounds[0])
+    assert.ok(size.height <= bounds[1])
+    assert.ok(Math.abs(size.width / size.height - area.width / area.height) < 1e-10)
+  }
+  assert.deepStrictEqual(M.previewDimensions({ width: 1600, height: 900 }, 380, 1000, 900),
+    { width: 380, height: 213.75 })
+  assert.deepStrictEqual(M.previewDimensions(null, 380, 1000, 900),
+    { width: 380, height: 213.75 })
+})
+
+test("preview size has the same longest side and area in either orientation", () => {
+  for (const preset of ["small", "medium", "large"]) {
+    const extent = M.previewWidth(preset)
+    const landscape = M.previewDimensions({ width: 1600, height: 900 }, extent, 2000, 2000)
+    const portrait = M.previewDimensions({ width: 900, height: 1600 }, extent, 2000, 2000)
+    assert.strictEqual(portrait.height, landscape.width)
+    assert.strictEqual(portrait.width, landscape.height)
+  }
+})
+
 test("previewLayout clamps windows hanging off screen", () => {
   const out = M.previewLayout([{ address: "a", at: [-100, 0], size: [300, 100] }], { x: 0, y: 0, width: 1000, height: 1000 }, 100, 100)
   assert.deepStrictEqual([out[0].x, out[0].width], [0, 20])
UPSTREAM_PATCH
