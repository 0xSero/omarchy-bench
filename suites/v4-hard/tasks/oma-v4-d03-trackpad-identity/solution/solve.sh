#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/project
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/DEVELOPMENT.md b/DEVELOPMENT.md
index 2942edb..256982e 100644
--- a/DEVELOPMENT.md
+++ b/DEVELOPMENT.md
@@ -67,9 +67,17 @@ This release identifier is separate from the backend's settings schema version.
 - `touchpad-state` / `touchpad-sensitivity`: inherited legacy CLI helpers,
   retained for compatibility; the current panel uses `trackpads.py` instead.
 
-The `apple` settings group intentionally retains the original grouping of Apple
-Magic Trackpad interfaces and now recognizes the built-in Apple trackpad. These
-Apple devices share settings when connected together. The `dell` ID recognizes
+Fresh `apple` settings groups include Magic Trackpad interfaces and the exact
+built-in names in `BUILTIN_APPLE` (Apple Silicon and Intel). Migration rekeys a
+lone legacy built-in group without changing its settings, undo history, or Lua.
+When another Apple group already exists, both groups stay separate, including
+unconfigured groups; discovery routes each remembered name to its saved owner.
+Multiple legacy groups also stay separate. No preference wins by dictionary order.
+Refresh commits validated JSON before reconciling generated rules, so a newly
+attached interface inherits a configured group's settings immediately; a failed
+apply or rule write retries on the next read. Normal refresh applies only changed
+groups; interrupted saves reconcile all configured rules from authoritative JSON.
+The `dell` ID recognizes
 one known Dell hardware name; other trackpads use their compositor device name.
 New groups have `configured: false` until their first explicit edit; generated
 Lua omits these groups. Missing `configured` means true for compatibility with
diff --git a/Model.js b/Model.js
index 2460827..a7bfa07 100644
--- a/Model.js
+++ b/Model.js
@@ -56,7 +56,7 @@ function parseTouchpadDevice(json) {
       if (raw.length === 0 || raw.length > MAX_DEVICE_NAME_CHARS) continue
       if (/[\x00-\x1f\x7f]/.test(raw)) continue
       var name = raw.toLowerCase()
-      if (name === "apple-mtp-multi-touch" || name.indexOf("touchpad") !== -1 || name.indexOf("trackpad") !== -1)
+      if (name === "apple-mtp-multi-touch" || name === "bcm5974" || name.indexOf("touchpad") !== -1 || name.indexOf("trackpad") !== -1)
         return raw
     }
   } catch (e) {}
diff --git a/README.md b/README.md
index 68bac7a..f5578c0 100644
--- a/README.md
+++ b/README.md
@@ -62,13 +62,19 @@ use **YYYY.MM.DD.N**: release date followed by a revision starting at 0 and
 increasing for additional releases that day. The tab screenshots show
 **2026.09.14.1**; the footer reflects the version you have installed.
 
-The built-in Apple Silicon trackpad (`apple-mtp-multi-touch`) and Apple Magic
-Trackpad interfaces share one set of Apple settings. The known
+Built-in Apple trackpads are recognized as Apple: Apple Silicon
+(`apple-mtp-multi-touch`, `apple-spi-trackpad`) and Intel Macs (`bcm5974`,
+`apple-spi-touchpad`, `apple-inc.-apple-internal-keyboard-/-trackpad-1`).
+Fresh installations group them with Apple Magic Trackpad interfaces.
+If an upgrade finds a previously saved built-in trackpad group, it keeps every
+setting and Restore previous entry. A lone group becomes **Apple**; if other
+Apple preferences already exist, the older group stays separate as
+**Apple (device name)** so neither set of preferences is overwritten. The known
 Dell touchpad is labeled Dell; other devices containing `touchpad` or `trackpad`
 in their Hyprland name are listed by that name. Disconnected devices retain their
 saved settings, and newly attached devices are discovered during state refreshes.
-Lenovo Synaptics touchpads are recognized by their `TM` part number even though
-names like `synaptics-tm3512-010` and `synaptics-tm3381-002` contain neither
+Synaptics TM touchpads (including Lenovo and HP models) are recognized by their
+`TM` part number even though names like `synaptics-tm3512-010` and `synaptics-tm3381-002` contain neither
 word. The part number is matched against the whole name, so a Synaptics mouse or
 any name carrying a suffix cannot match it. The separate TrackPoint is excluded.
 Other trackpads whose names omit both words may still need an explicit detection
diff --git a/test-selection.js b/test-selection.js
index 1ddb6f1..80d9bdf 100644
--- a/test-selection.js
+++ b/test-selection.js
@@ -335,4 +335,12 @@ function context() {
   ctx.editingCurve = true;
   assert.equal(ctx.keyboardNavigationBlocked(), true, 'curve editor keeps its existing focus behavior');
 }
+
+// Keep the inherited device parser usable for Intel Mac installations.
+{
+  const model = require('./Model.js');
+  for (const name of ['bcm5974', 'apple-spi-trackpad', 'apple-mtp-multi-touch'])
+    assert.equal(model.parseTouchpadDevice(JSON.stringify({mice: [{name}]})), name);
+  assert.equal(model.parseTouchpadDevice(JSON.stringify({mice: [{name: 'bcm5974-mouse'}]})), '');
+}
 console.log('Passed: device selection, fine scroll steps, stale-read rejection, debounce ordering, timeout recovery, and IPC configuration.');
diff --git a/test_install.py b/test_install.py
index 500b9aa..725971f 100644
--- a/test_install.py
+++ b/test_install.py
@@ -191,6 +191,36 @@ else:
         # The X280 reports the same Synaptics family as a different part number.
         self.assert_lenovo_touchpad_round_trip('synaptics-tm3381-002')
 
+    def test_spi_and_intel_apple_discovery_persist_without_touching_other_devices(self):
+        for name in ('apple-spi-trackpad', 'bcm5974', 'apple-spi-touchpad',
+                     'apple-inc.-apple-internal-keyboard-/-trackpad-1'):
+            self.devices.write_text(json.dumps({'mice': [{'name': name}, {'name': 'usb-mouse'}]}))
+            initial = self.call('state')['devices']
+            self.assertEqual([row['id'] for row in initial], ['apple'])
+            self.assertTrue(initial[0]['connected'])
+            self.call('set', 'apple', 'scroll_factor', '0.15')
+            updated = self.call('state')['devices'][0]
+            self.assertIn(name, updated['names'])
+            self.assertEqual(updated['settings']['scroll_factor'], 0.15)
+            self.assertNotIn('usb-mouse', (self.root / 'eval.log').read_text())
+
+    def test_legacy_spi_upgrade_preserves_preferences_across_process_restarts(self):
+        self.devices.write_text('{"mice": [{"name": "apple-spi-trackpad"}]}')
+        self.call('state')
+        self.call('set', 'apple', 'scroll_factor', '0.34')
+        state_file = self.root / 'state/omarchy/local-touchpads/settings.json'
+        state = json.loads(state_file.read_text())
+        group = state['devices'].pop('apple')
+        group.update(id='apple-spi-trackpad', label='apple-spi-trackpad')
+        state['devices']['apple-spi-trackpad'] = group
+        state_file.write_text(json.dumps(state))
+        before = (self.root / 'eval.log').read_bytes()
+        after = self.call('state')
+        self.assertEqual(after['devices'][0]['id'], 'apple')
+        self.assertEqual(after['devices'][0]['settings']['scroll_factor'], 0.34)
+        self.assertEqual(after, self.call('state'))
+        self.assertEqual((self.root / 'eval.log').read_bytes(), before)
+
     def test_future_state_is_preserved_byte_for_byte(self):
         self.call('state')
         state = self.root / 'state/omarchy/local-touchpads/settings.json'
diff --git a/test_trackpads.py b/test_trackpads.py
index dbb2535..b0c1136 100644
--- a/test_trackpads.py
+++ b/test_trackpads.py
@@ -1,5 +1,7 @@
 import copy
 import importlib.util
+import io
+from itertools import product
 import json
 import os
 from pathlib import Path
@@ -27,6 +29,213 @@ class TrackpadTests(unittest.TestCase):
             g['settings']={'enabled':True,'sensitivity':0.3 if g['id']=='dell' else 0.1,'scroll_factor':0.2,'natural_scroll':False,'tap_to_click':True,'clickfinger_behavior':True,'disable_while_typing':True}
         self.state={'version':1,'devices':self.groups}
 
+    def legacy_apple_state(self, name, with_apple=False):
+        state = m.migrate(self.state)
+        raw = copy.deepcopy(state['devices']['apple'])
+        raw.update(id=name, label=name, names=[name], configured=True)
+        raw['previous_pointer_feel'] = {'profile': 'flat', 'curve': dict(m.DEFAULT_CURVE)}
+        raw['settings']['scroll_factor'] = 0.34
+        if not with_apple:
+            del state['devices']['apple']
+        state['devices'][name] = raw
+        return state
+
+    def run_main(self, names, *args):
+        def compositor(*command):
+            if command == ('devices', '-j'):
+                return json.dumps({'mice': [{'name': n} for n in names]})
+            return 'ok'
+        with patch.object(m, 'hypr', side_effect=compositor) as run, \
+                patch.object(m.sys, 'argv', ['trackpads.py', *args]), \
+                patch('sys.stdout', new_callable=io.StringIO) as output:
+            m.main()
+        return json.loads(output.getvalue()), run
+
+    def test_all_builtin_apple_names_are_grouped_without_mouse(self):
+        names = sorted(m.BUILTIN_APPLE)
+        groups = m.group_devices([{'name': n} for n in names + ['usb-mouse', 'bcm5974-mouse']])
+        self.assertEqual(set(groups), {'apple'})
+        self.assertEqual(groups['apple']['names'], names)
+
+    def test_lone_legacy_builtin_rekeys_without_changing_settings_or_undo(self):
+        for name in sorted(m.LEGACY_APPLE):
+            state = self.legacy_apple_state(name)
+            before = copy.deepcopy(state)
+            migrated = m.migrate(state)
+            self.assertNotIn(name, migrated['devices'])
+            expected = dict(state['devices'][name], id='apple', label='Apple')
+            self.assertEqual(migrated['devices']['apple'], expected)
+            self.assertEqual(m.lua_for(migrated['devices']), m.lua_for(state['devices']))
+            self.assertEqual(m.migrate(migrated), migrated)
+            self.assertEqual(state, before)
+            with patch.object(m, 'hypr'):
+                changed = m.change(migrated, name, 'scroll_factor', 0.1)
+            self.assertEqual(changed['devices']['apple']['settings']['scroll_factor'], 0.1)
+            self.assertEqual(changed['devices']['dell'], migrated['devices']['dell'])
+
+    def test_apple_collision_preserves_both_preferences_and_refresh_ownership(self):
+        for name in sorted(m.LEGACY_APPLE):
+            for configured, legacy_configured in product((False, True), repeat=2):
+                state = self.legacy_apple_state(name, with_apple=True)
+                state['devices'][name]['configured'] = legacy_configured
+                state['devices']['apple']['configured'] = configured
+                state['devices']['apple']['settings']['scroll_factor'] = 0.7
+                before_rules = m.lua_for(state['devices'])
+                m.save(state)
+                for names in ([name, 'apple-inc.-magic-trackpad'], [], [name]):
+                    view, run = self.run_main(names, 'state')
+                    saved = json.loads(m.STATE.read_text())
+                    self.assertEqual(set(saved['devices']), set(state['devices']))
+                    for key in state['devices']:
+                        self.assertEqual(saved['devices'][key]['settings'], state['devices'][key]['settings'])
+                        self.assertEqual(saved['devices'][key].get('previous_pointer_feel'),
+                                         state['devices'][key].get('previous_pointer_feel'))
+                    self.assertEqual(m.lua_for(saved['devices']), before_rules)
+                    raw = next(row for row in view['devices'] if row['id'] == name)
+                    self.assertEqual(raw['label'], 'Apple (' + name + ')')
+                    self.assertEqual(raw['connected'], name in names)
+                    self.assertFalse(any(call.args[0] == 'eval' for call in run.call_args_list))
+                with patch.object(m, 'hypr') as run:
+                    changed = m.change(saved, name, 'sensitivity', -0.2)
+                self.assertEqual(changed['devices']['apple'], saved['devices']['apple'])
+                self.assertNotIn('magic-trackpad', run.call_args.args[1])
+
+    def test_configured_group_new_interface_applies_before_rules_are_marked_current(self):
+        state = m.migrate(self.state)
+        m.save(state)
+        name = 'apple-mtp-multi-touch'
+        _, run = self.run_main([name], 'state')
+        self.assertTrue(any(call.args[0] == 'eval' and name in call.args[1]
+                            for call in run.call_args_list))
+        _, run = self.run_main([name], 'state')
+        self.assertFalse(any(call.args[0] == 'eval' for call in run.call_args_list))
+
+    def test_new_interface_refresh_failure_retries_from_authoritative_json(self):
+        for fail_target in ('eval', 'generated'):
+            state = m.migrate(self.state)
+            m.save(state)
+            original = m.atomic_write
+            def write(path, content):
+                if path == m.GENERATED and fail_target == 'generated':
+                    raise OSError('rules unavailable')
+                return original(path, content)
+            def compositor(*args):
+                if args[0] == 'devices':
+                    return '{"mice": [{"name": "apple-mtp-multi-touch"}]}'
+                if fail_target == 'eval':
+                    raise RuntimeError('compositor unavailable')
+                return 'ok'
+            with patch.object(m, 'hypr', side_effect=compositor), \
+                    patch.object(m, 'atomic_write', side_effect=write), \
+                    patch.object(m.sys, 'argv', ['trackpads.py', 'state']):
+                with self.assertRaises((OSError, RuntimeError)):
+                    m.main()
+            self.assertEqual(m.GENERATED.read_text(), m.lua_for(state['devices']))
+            self.assertIn('apple-mtp-multi-touch', json.loads(m.STATE.read_text())['devices']['apple']['names'])
+            _, run = self.run_main(['apple-mtp-multi-touch'], 'state')
+            self.assertTrue(any(call.args[0] == 'eval' for call in run.call_args_list))
+            self.assertEqual(m.GENERATED.read_text(), m.lua_for(json.loads(m.STATE.read_text())['devices']))
+
+    def test_new_interface_refresh_leaves_unrelated_groups_out_of_live_apply(self):
+        m.save(m.migrate(self.state))
+        _, run = self.run_main(['apple-mtp-multi-touch'], 'state')
+        applied = [call.args[1] for call in run.call_args_list if call.args[0] == 'eval']
+        self.assertEqual(len(applied), 1)
+        self.assertNotIn('ven_06cb', applied[0])
+        self.assertIn('apple-mtp-multi-touch', applied[0])
+
+    def test_legacy_rekey_main_accepts_stale_edit_and_preserves_other_groups(self):
+        for name in sorted(m.LEGACY_APPLE):
+            state = self.legacy_apple_state(name)
+            m.save(state)
+            view, run = self.run_main([name], 'set', name, 'scroll_factor', '0.15')
+            rows = {row['id']: row for row in view['devices']}
+            self.assertEqual(rows['apple']['settings']['scroll_factor'], 0.15)
+            self.assertTrue(rows['apple']['connected'])
+            self.assertEqual(rows['dell']['settings'], state['devices']['dell']['settings'])
+            self.assertEqual(sum(call.args[0] == 'eval' for call in run.call_args_list), 1)
+
+    def test_two_legacy_builtin_groups_keep_independent_owners_without_apple(self):
+        state = self.legacy_apple_state('bcm5974')
+        spi = self.legacy_apple_state('apple-spi-trackpad')['devices']['apple-spi-trackpad']
+        spi['settings']['scroll_factor'] = 0.1
+        state['devices']['apple-spi-trackpad'] = spi
+        m.save(state)
+        view, _ = self.run_main(['bcm5974', 'apple-spi-trackpad'], 'state')
+        rows = {row['id']: row for row in view['devices']}
+        self.assertEqual(set(rows), set(state['devices']))
+        self.assertEqual(rows['bcm5974']['settings']['scroll_factor'], 0.34)
+        self.assertEqual(rows['apple-spi-trackpad']['settings']['scroll_factor'], 0.1)
+        self.assertTrue(rows['bcm5974']['connected'])
+        self.assertTrue(rows['apple-spi-trackpad']['connected'])
+
+    def test_interface_limit_rejects_refresh_without_writing_or_applying(self):
+        state = m.migrate(self.state)
+        state['devices']['apple']['names'] = ['apple-inc.-magic-trackpad-' + str(i) for i in range(32)]
+        m.save(state)
+        before = (m.STATE.read_bytes(), m.GENERATED.read_bytes())
+        with self.assertRaisesRegex(ValueError, 'Invalid trackpad names'):
+            self.run_main(['apple-mtp-multi-touch'], 'state')
+        self.assertEqual((m.STATE.read_bytes(), m.GENERATED.read_bytes()), before)
+
+    def test_legacy_curve_refresh_succeeds_first_time(self):
+        for generated in (None, '-- rules from an older version\n'):
+            state = copy.deepcopy(self.state)
+            state['devices']['apple']['settings'].update(
+                accel_profile='custom', curve={'precision': 0.4, 'transition': 0.9, 'fast': 1.6})
+            m.STATE.write_text(json.dumps(state))
+            if generated is None:
+                m.GENERATED.unlink(missing_ok=True)
+            else:
+                m.GENERATED.write_text(generated)
+            _, run = self.run_main(['apple-inc.-magic-trackpad'], 'state')
+            migrated = m.migrate(state)
+            self.assertEqual(json.loads(m.STATE.read_text()), migrated)
+            self.assertEqual(m.GENERATED.read_text(), m.lua_for(migrated['devices']))
+            self.assertEqual(sum(call.args[0] == 'eval' for call in run.call_args_list), 1)
+            _, run = self.run_main(['apple-inc.-magic-trackpad'], 'state')
+            self.assertFalse(any(call.args[0] == 'eval' for call in run.call_args_list))
+
+    def test_damaged_rules_and_new_interface_reapply_all_groups_once(self):
+        m.save(m.migrate(self.state))
+        m.GENERATED.write_text('-- damaged rules\n')
+        _, run = self.run_main(['apple-mtp-multi-touch'], 'state')
+        applied = [call.args[1] for call in run.call_args_list if call.args[0] == 'eval']
+        self.assertEqual(len(applied), 1)
+        self.assertIn('apple-mtp-multi-touch', applied[0])
+        self.assertIn('ven_06cb', applied[0])
+        self.assertEqual(m.GENERATED.read_text(), m.lua_for(json.loads(m.STATE.read_text())['devices']))
+        _, run = self.run_main(['apple-mtp-multi-touch'], 'state')
+        self.assertFalse(any(call.args[0] == 'eval' for call in run.call_args_list))
+
+    def test_refresh_json_write_failure_leaves_rules_and_runtime_untouched(self):
+        m.save(m.migrate(self.state))
+        before = (m.STATE.read_bytes(), m.GENERATED.read_bytes())
+        write = m.atomic_write
+        def fail_json(path, content):
+            if path == m.STATE:
+                raise OSError('state unavailable')
+            return write(path, content)
+        with patch.object(m, 'atomic_write', side_effect=fail_json), \
+                patch.object(m, 'hypr', return_value='{"mice":[{"name":"apple-mtp-multi-touch"}]}') as run, \
+                patch.object(m.sys, 'argv', ['trackpads.py', 'state']):
+            with self.assertRaisesRegex(OSError, 'state unavailable'):
+                m.main()
+        self.assertEqual((m.STATE.read_bytes(), m.GENERATED.read_bytes()), before)
+        self.assertFalse(any(call.args[0] == 'eval' for call in run.call_args_list))
+        _, run = self.run_main(['apple-mtp-multi-touch'], 'state')
+        self.assertTrue(any(call.args[0] == 'eval' for call in run.call_args_list))
+        self.assertIn('apple-mtp-multi-touch', json.loads(m.STATE.read_text())['devices']['apple']['names'])
+
+    def test_legacy_sensitivity_import_accepts_ps2_slash(self):
+        name = 'synps/2-synaptics-touchpad'
+        legacy = 'hl.device({ name = "' + name + '", sensitivity = -0.4 })'
+        with patch.object(m, 'defaults', return_value=self.groups['dell']['settings']), \
+                patch.object(m, 'read_state_file', return_value=legacy):
+            state = m.initialize(m.group_devices([{'name': name}]))
+        self.assertEqual(state['devices'][name]['settings']['sensitivity'], -0.4)
+        self.assertFalse(state['devices'][name]['configured'])
+
     def test_state_files_reject_links_special_files_and_large_input(self):
         target = m.STATE.parent / 'target'
         target.write_text('keep me')
@@ -212,7 +421,7 @@ class TrackpadTests(unittest.TestCase):
     def test_lenovo_synaptics_without_touchpad_suffix_excludes_trackpoint(self):
         # TM3512-010 and TM3381-002 (ThinkPad X280) are one Synaptics family.
         # The suffixed name proves the match is anchored to the whole name.
-        names = ['synaptics-tm3512-010', 'synaptics-tm3381-002']
+        names = ['synaptics-tm3512-010', 'synaptics-tm3381-002', 'synaptics-tm2768-001']
         others = ['tpps/2-elan-trackpoint', 'usb-mouse', 'synaptics-usb-mouse',
                   'synaptics-tm3381-002-trackpoint']
         groups = m.group_devices([{'name': n} for n in names + others])
diff --git a/trackpads.py b/trackpads.py
index d936860..e284203 100644
--- a/trackpads.py
+++ b/trackpads.py
@@ -24,6 +24,9 @@ BOOLS = {'enabled', 'natural_scroll', 'tap_to_click', 'disable_while_typing', 'c
 RANGES = {'sensitivity': (-1, 1), 'scroll_factor': (0.001, 10), 'scroll_scale': (0.1, 10)}
 DEFAULT_CURVE = {'precision': 0.3, 'start': 0.8, 'end': 2.8, 'fast': 1.6}
 MAX_STATE_BYTES = 1024 * 1024
+BUILTIN_APPLE = {'apple-mtp-multi-touch', 'apple-spi-trackpad', 'apple-spi-touchpad',
+                 'bcm5974', 'apple-inc.-apple-internal-keyboard-/-trackpad-1'}
+LEGACY_APPLE = BUILTIN_APPLE - {'apple-mtp-multi-touch'}
 CURVE_RANGES = {'precision': (0.01, 10), 'start': (0, 3.8), 'end': (0.2, 4), 'fast': (0.01, 10)}
 
 
@@ -158,11 +161,11 @@ def group_devices(mice):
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
@@ -386,24 +389,39 @@ def restore_previous(state, key, persist=True):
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
 
 
@@ -427,7 +445,7 @@ def initialize(live):
     # Import the old panel's Dell-only pointer setting without executing its Lua.
     legacy = STATE_ROOT / 'omarchy/toggles/hypr/touchpad-settings.lua'
     text = read_state_file(legacy) or ''
-    overrides = dict(re.findall(r'hl\.device\(\{ name = "([A-Za-z0-9_.:+-]+)", sensitivity = (-?[0-9.]+) \}\)', text))
+    overrides = dict(re.findall(r'hl\.device\(\{ name = "([A-Za-z0-9_.:/+-]+)", sensitivity = (-?[0-9.]+) \}\)', text))
     for group in devices.values():
         group['configured'] = False
         group['settings'] = dict(base)
@@ -437,6 +455,24 @@ def initialize(live):
     return {'version': 1, 'devices': devices}
 
 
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
+
+
 def snapshot(state, live):
     rows = []
     for key in sorted(state['devices'], key=lambda k: (k != 'apple', k != 'dell', k)):
@@ -474,11 +510,28 @@ def migrate(state):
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
@@ -506,11 +559,8 @@ def change(state, key, option, value):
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
@@ -551,12 +601,10 @@ def main():
             save(state)
         else:
             raise ValueError('Trackpads have not been initialized')
-        upgraded = migrate(state)
-        if upgraded != state:
-            save(upgraded)
-            state = upgraded
-        # Keep saved settings while discovering trackpads attached after first run.
         previous = copy.deepcopy(state)
+        state = migrate(state)
+        live = saved_device_owners(live, state)
+        # Keep saved settings while discovering trackpads attached after first run.
         new_devices = {key: group for key, group in live.items() if key not in state['devices']}
         if new_devices:
             state['devices'].update(initialize(new_devices)['devices'])
@@ -565,10 +613,13 @@ def main():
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
 
 
UPSTREAM_PATCH
