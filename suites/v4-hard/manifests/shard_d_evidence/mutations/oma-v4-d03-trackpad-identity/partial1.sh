#!/usr/bin/env bash
# Recognize the newly reported devices without migrating their existing preferences.
set -euo pipefail
cd /home/omarchy/project
git apply --whitespace=nowarn - <<'PARTIAL_REPAIR'
--- a/Model.js
+++ b/Model.js
@@ -56,7 +56,7 @@
       if (raw.length === 0 || raw.length > MAX_DEVICE_NAME_CHARS) continue
       if (/[\x00-\x1f\x7f]/.test(raw)) continue
       var name = raw.toLowerCase()
-      if (name === "apple-mtp-multi-touch" || name.indexOf("touchpad") !== -1 || name.indexOf("trackpad") !== -1)
+      if (name === "apple-mtp-multi-touch" || name === "bcm5974" || name.indexOf("touchpad") !== -1 || name.indexOf("trackpad") !== -1)
         return raw
     }
   } catch (e) {}
--- a/trackpads.py
+++ b/trackpads.py
@@ -24,6 +24,9 @@
 RANGES = {'sensitivity': (-1, 1), 'scroll_factor': (0.001, 10), 'scroll_scale': (0.1, 10)}
 DEFAULT_CURVE = {'precision': 0.3, 'start': 0.8, 'end': 2.8, 'fast': 1.6}
 MAX_STATE_BYTES = 1024 * 1024
+BUILTIN_APPLE = {'apple-mtp-multi-touch', 'apple-spi-trackpad', 'apple-spi-touchpad',
+                 'bcm5974', 'apple-inc.-apple-internal-keyboard-/-trackpad-1'}
+LEGACY_APPLE = BUILTIN_APPLE - {'apple-mtp-multi-touch'}
 CURVE_RANGES = {'precision': (0.01, 10), 'start': (0, 3.8), 'end': (0.2, 4), 'fast': (0.01, 10)}
 
 
@@ -158,11 +161,11 @@
     groups = {}
     for mouse in mice:
         name = mouse['name']
-        is_builtin_apple = name == 'apple-mtp-multi-touch'
+        is_builtin_apple = name in BUILTIN_APPLE
         # Lenovo Synaptics touchpads report a part number instead of a device
         # type, e.g. 'synaptics-tm3381-002' on the X280 or 'synaptics-tm3512-010'
         # elsewhere. Matching the whole name keeps a suffixed TrackPoint name out.
-        is_known_touchpad = is_builtin_apple or re.fullmatch(r'synaptics-tm[0-9]{4}-[0-9]{3}', name)
+        is_known_touchpad = is_builtin_apple or re.fullmatch(r'synaptics-tm[0-9]{4}-[0-9]{3}', name) is not None
         if not is_known_touchpad and not re.search('touchpad|trackpad', name, re.I):
             continue
         validate_name(name)
PARTIAL_REPAIR
