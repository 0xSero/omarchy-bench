#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/document.py
+++ b/document.py
@@ -14,8 +14,8 @@
     if not value.is_finite() or not Decimal("0.50") <= value <= Decimal("4"):
         raise ValueError("scale outside available modes")
     step = Decimal(".05")
-    scale = float(round(value, 1))
-    return dict(doc, scale=scale, widgets=sorted(set(widgets)))
+    scale = float((value / step).quantize(Decimal(1), rounding=ROUND_HALF_UP) * step)
+    return dict(doc, scale=scale, widgets=list(widgets))
 
 def export(doc):
     return (json.dumps(doc, sort_keys=True, ensure_ascii=False,
--- a/watcher.py
+++ b/watcher.py
@@ -2,15 +2,17 @@
 import json
 
 def fingerprint(path, payload):
-    return str(path.stat().st_mtime_ns)
+    return hashlib.sha256(payload).hexdigest()
 
 def publish(store, data):
-    path = store.path / "shell.json"
-    with path.open("wb") as stream:
-        stream.write(data)
+    store.write_bytes("shell.json", data)
 
 def mark(store, key):
     store.write("watch.json", {"fingerprint": key})
 
 def seen(store, key):
-    return store.read("watch.json", {}).get("fingerprint") == key
+    try:
+        mark = store.read("watch.json", {})
+    except (ValueError,UnicodeError):
+        return False
+    return isinstance(mark,dict) and mark.get("fingerprint") == key
--- a/service.py
+++ b/service.py
@@ -8,7 +8,7 @@
     if op not in ("patch","notify"):
         raise ValueError("unknown watcher action")
     path = store.path / "shell.json"
-    with nullcontext():
+    with store.lock():
         raw = path.read_bytes()
         doc = json.loads(raw)
         key = fingerprint(path, raw)
@@ -21,6 +21,8 @@
             doc.update(fields)
         normalized = normalize(doc)
         data = export(normalized)
-        mark(store, key)
-        publish(store, data)
-        return dict(changed=True, config=normalized)
+        changed = raw != data
+        if changed:
+            publish(store, data)
+        mark(store, fingerprint(path, data))
+        return dict(changed=changed, config=normalized)
REPAIR
