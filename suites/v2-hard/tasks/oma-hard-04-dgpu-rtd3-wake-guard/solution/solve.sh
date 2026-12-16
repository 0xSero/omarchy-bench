#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/pci.py
+++ b/pci.py
@@ -13,5 +13,5 @@
     for node in sorted(bus.iterdir()):
         vendor = read(node/"vendor")
         kind = read(node/"class")
-        if vendor == "0x10de":
+        if vendor == "0x10de" and len(kind) == 8 and kind.startswith("0x03") and all(c in "0123456789abcdef" for c in kind[2:]):
             yield node, read(node/"power/runtime_status")
--- a/telemetry.py
+++ b/telemetry.py
@@ -14,6 +14,17 @@
     return value
 
 def observe(root, node, runtime, now, row):
-    watts = query(root, node.name)
-    row["watts"] = watts
-    return {"state":"active" if runtime == "active" else "idle", "watts":watts}
+    if runtime != "active":
+        row.pop("since", None)
+        row.pop("attempt", None)
+        state = "idle"
+    elif now - row.setdefault("since", now) < 200:
+        state = "warming"
+    else:
+        state = "active"
+        if "attempt" not in row or now - row["attempt"] >= 1000:
+            row["attempt"] = now
+            sample = query(root, node.name)
+            if sample is not None:
+                row["watts"] = sample
+    return {"state":state, "watts":row.get("watts")}
--- a/service.py
+++ b/service.py
@@ -7,11 +7,11 @@
     if request["op"] != "poll":
         raise ValueError("unrecognized telemetry action")
     now = integer(request, "now")
-    with nullcontext():
+    with store.lock():
         history = store.read("gpu-cache.json", {})
         result = {}
         for node, status in enumerate_cards(store.path):
-            row = history.setdefault("gpu", {})
+            row = history.setdefault(node.name, {})
             result[node.name] = observe(store.path, node, status, now, row)
-        store.write("gpu-cache.json", history)
+        store.write("gpu-cache.json", {addr:history[addr] for addr in result})
         return result
REPAIR
