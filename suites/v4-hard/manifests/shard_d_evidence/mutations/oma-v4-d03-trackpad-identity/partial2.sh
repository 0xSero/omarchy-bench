#!/usr/bin/env bash
# Merge live devices by their discovered family even when two saved owners exist.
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
@@ -386,24 +389,39 @@
     clear_pending()
 
 
-def save(state):
+def validate_persisted(state):
     validate_state(state)
     for group in state['devices'].values():
         if group['settings'].get('accel_profile') == 'custom':
             validate_native_curve(group['settings'].get('curve', DEFAULT_CURVE))
+
+
+def save(state):
+    validate_persisted(state)
     atomic_write(GENERATED, lua_for(state['devices']))
     atomic_write(STATE, json.dumps(state, indent=2) + '\n')
 
 
-def reconcile_generated(state):
+def reconcile_generated(state, previous=None):
     """Recover a removed rule file or an interrupted two-file save from JSON."""
     expected = lua_for(state['devices'])
-    if read_state_file(GENERATED) == expected:
+    stored = read_state_file(GENERATED)
+    if stored == expected:
         return
     for group in state['devices'].values():
         if group['settings'].get('accel_profile') == 'custom':
             validate_native_curve(group['settings'].get('curve', DEFAULT_CURVE))
-    hypr('eval', expected)
+    groups = state['devices']
+    if previous is not None:
+        # Old curve formats cannot be rendered by the current Lua serializer.
+        previous = migrate(previous)
+    if previous is not None and stored == lua_for(previous['devices']):
+        # Normal discovery updates only the affected groups. After interruption,
+        # the rule file no longer matches previous JSON, so reapply all saved rules.
+        groups = {key: group for key, group in groups.items()
+                  if key not in previous['devices']
+                  or lua_for({key: group}) != lua_for({key: previous['devices'][key]})}
+    hypr('eval', lua_for(groups))
     atomic_write(GENERATED, expected)
 
 
@@ -427,7 +445,7 @@
     # Import the old panel's Dell-only pointer setting without executing its Lua.
     legacy = STATE_ROOT / 'omarchy/toggles/hypr/touchpad-settings.lua'
     text = read_state_file(legacy) or ''
-    overrides = dict(re.findall(r'hl\.device\(\{ name = "([A-Za-z0-9_.:+-]+)", sensitivity = (-?[0-9.]+) \}\)', text))
+    overrides = dict(re.findall(r'hl\.device\(\{ name = "([A-Za-z0-9_.:/+-]+)", sensitivity = (-?[0-9.]+) \}\)', text))
     for group in devices.values():
         group['configured'] = False
         group['settings'] = dict(base)
@@ -435,6 +453,24 @@
             if name in overrides:
                 group['settings']['sensitivity'] = validate_setting('sensitivity', float(overrides[name]))
     return {'version': 1, 'devices': devices}
+
+
+def saved_device_owners(live, state):
+    """Route known interfaces to their saved group before grouping new devices.
+
+    Older SPI/Intel workarounds may coexist with separately configured Apple
+    devices. Their preferences and undo history must remain independent.
+    """
+    owners = {name: key for key, group in state['devices'].items() for name in group['names']}
+    routed = {}
+    for key, group in live.items():
+        for name in group['names']:
+            owner = owners.get(name, key)
+            identity = state['devices'].get(owner, group)
+            row = routed.setdefault(owner, {'id': owner, 'label': identity['label'], 'names': []})
+            if name not in row['names']:
+                row['names'].append(name)
+    return routed
 
 
 def snapshot(state, live):
@@ -474,11 +510,28 @@
             if previous['profile'] == 'mac':
                 previous['profile'] = 'custom'
     updated['version'] = 4
+    validate_state(updated)
+    devices = updated['devices']
+    legacy = [key for key in LEGACY_APPLE if key in devices
+              and devices[key]['names'] == [key]]
+    if 'apple' not in devices and len(legacy) == 1:
+        key = legacy[0]
+        # Preserve dictionary order, and therefore byte-identical generated rules.
+        updated['devices'] = {('apple' if old == key else old):
+                              (dict(group, id='apple', label='Apple') if old == key else group)
+                              for old, group in devices.items()}
+    else:
+        for key in legacy:
+            devices[key]['label'] = 'Apple (' + key + ')'
     return validate_state(updated)
 
 
 def change(state, key, option, value):
     validate_state(state)
+    if key not in state['devices'] and key in LEGACY_APPLE:
+        # A queued UI edit can still carry the pre-migration ID.
+        key = next((owner for owner, group in state['devices'].items()
+                    if key in group['names']), key)
     if key not in state['devices']:
         raise ValueError('Unknown trackpad')
     updated = copy.deepcopy(state)
@@ -506,11 +559,8 @@
             old_scale = settings.get('scroll_scale', max(1, settings['scroll_factor']))
             settings['scroll_factor'] = round(settings['scroll_factor'] * value / old_scale, 6)
         settings[option] = value
-    validate_state(updated)
     # Validate every persisted curve before touching the compositor or disk.
-    for group in updated['devices'].values():
-        if group['settings'].get('accel_profile') == 'custom':
-            validate_native_curve(group['settings'].get('curve', DEFAULT_CURVE))
+    validate_persisted(updated)
     atomic_write(STATE.with_suffix('.pending.json'), json.dumps({'state': state, 'device': key}))
     saving = False
     try:
@@ -551,12 +601,10 @@
             save(state)
         else:
             raise ValueError('Trackpads have not been initialized')
-        upgraded = migrate(state)
-        if upgraded != state:
-            save(upgraded)
-            state = upgraded
+        previous = copy.deepcopy(state)
+        state = migrate(state)
+        live = dict(live)
         # Keep saved settings while discovering trackpads attached after first run.
-        previous = copy.deepcopy(state)
         new_devices = {key: group for key, group in live.items() if key not in state['devices']}
         if new_devices:
             state['devices'].update(initialize(new_devices)['devices'])
@@ -565,10 +613,13 @@
             if key in state['devices']:
                 state['devices'][key]['names'] = sorted(set(state['devices'][key]['names'] + group['names']))
         if state != previous:
-            save(state)
+            validate_persisted(state)
+            # JSON is authoritative. Keep the previous rule file until live
+            # reconciliation succeeds, so a failed/interrupted refresh retries.
+            atomic_write(STATE, json.dumps(state, indent=2) + '\n')
+        reconcile_generated(state, previous)
         if command == 'set':
             state = change(state, sys.argv[2], sys.argv[3], value)
-        reconcile_generated(state)
         print(json.dumps(snapshot(state, live)))
 
 
PARTIAL_REPAIR
