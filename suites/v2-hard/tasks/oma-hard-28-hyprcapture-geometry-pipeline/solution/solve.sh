#!/bin/bash
set -eu
cd /home/omarchy/hyprcapture-geometry-pipeline
git apply --whitespace=nowarn - <<'REPAIR'
--- a/composition.py
+++ b/composition.py
@@ -24,7 +24,7 @@
             if not 0 <= sy < h:
                 continue
             for x in range(width):
-                sx = floor((rx + x / scale - number(m["x"])) * factor)
+                sx = floor((rx + (2 * x + 1) / (2 * scale) - number(m["x"])) * factor)
                 if 0 <= sx < w:
                     src = (sy * w + sx) * 3
                     dst = (y * width + x) * 3
@@ -34,7 +34,7 @@
         color = bytes(ann["color"])
         if len(color) != 3:
             raise ValueError("invalid color")
-        for v in range(max(y, 0), min(max(y, 0) + h, height)):
+        for v in range(max(y, 0), min(y + h, height)):
             for u in range(max(x, 0), min(x + w, width)):
                 offset = 3 * (v * width + u)
                 pixels[offset : offset + 3] = color
--- a/storage.py
+++ b/storage.py
@@ -5,13 +5,12 @@
 def publish(folder, fmt, data):
     folder = folder.absolute()
     folder.mkdir(parents=True, exist_ok=True)
-    # Each encoder owns its publish lock.
-    with (folder / (".capture." + fmt + ".lock")).open("a") as lock:
+    with (folder / ".capture.lock").open("a") as lock:
         fcntl.flock(lock, fcntl.LOCK_EX)
         numbers = []
         for p in folder.iterdir():
             match = re.fullmatch(r"capture-(\d{6,})\.(?:png|ppm)", p.name)
-            if match and p.suffix == "." + fmt:
+            if match:
                 numbers.append(int(match[1]))
         dest = folder / f"capture-{max(numbers, default=0) + 1:06}.{fmt}"
         with tempfile.NamedTemporaryFile(dir=folder, delete=False) as t:
--- a/dispatch.py
+++ b/dispatch.py
@@ -9,7 +9,7 @@
         "none": [],
     }[clipboard]
     notify = {
-        "internal": ["notify-send", "Capture", str(dest)],
+        "internal": ["hyprcapture-notify", str(dest)],
         "system": ["notify-send", "Capture", str(dest)],
         "none": [],
     }[notification]
REPAIR
