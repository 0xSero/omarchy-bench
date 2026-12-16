#!/bin/sh
set -eu
cd /home/omarchy/market-plugin
git apply --no-index --whitespace=nowarn - <<'REPAIR'
--- a/lease.py
+++ b/lease.py
@@ -19,12 +19,15 @@
 def expire(store):
     lease = store.read("preview.json", None)
     if lease and now() >= lease["deadline"]:
+        switch(store, lease["prior"])
         store.write("preview.json", None)
         return None
     return lease
 
 def arm(store, token, deadline):
-    pass
+    subprocess.Popen([sys.executable, __file__, store.path, token, str(deadline)],
+                     start_new_session=True, stdin=subprocess.DEVNULL,
+                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
 
 if __name__ == "__main__":
     root, token, deadline = sys.argv[1:]
--- a/service.py
+++ b/service.py
@@ -10,11 +10,13 @@
     client = text(request,"client")
     with store.lock():
         lease = expire(store)
-        owned = bool(lease)
+        owned = lease is not None and lease["client"] == client
         if op == "status":
             return dict(profile=display(store)["profile"], pending=bool(lease),
                         token=lease["token"] if owned else None)
         if op == "preview":
+            if lease:
+                raise ValueError("preview busy")
             ttl = integer(request,"ttl_ms",100)
             if ttl > 10000:
                 raise ValueError("preview TTL exceeds limit")
@@ -27,7 +29,7 @@
             return lease["token"]
         if op not in ("keep","cancel"):
             raise ValueError("unknown preview action")
-        if not owned:
+        if not owned or request.get("token") != lease["token"]:
             return False
         if op == "cancel":
             switch(store, lease["prior"])
--- a/layout.py
+++ b/layout.py
@@ -1,5 +1,5 @@
 def measure(available, rows):
     height = min(available, 44 + 32 * rows)
-    footer = 44
-    body = min(rows * 32, height)
+    footer = min(height, 44)
+    body = height - footer
     return dict(height=height, body=body, footer=footer)
--- a/CompactPanel.qml
+++ b/CompactPanel.qml
@@ -2,7 +2,7 @@
 Item {
     property int availableHeight: 600
     property int rowCount: 0
-    readonly property int footerHeight: 44
-    readonly property int bodyHeight: Math.min(rowCount * 32, height)
-    height: Math.min(availableHeight, bodyHeight + footerHeight)
+    readonly property int footerHeight: Math.min(44, height)
+    readonly property int bodyHeight: height - footerHeight
+    height: Math.min(availableHeight, 44 + 32 * rowCount)
 }
REPAIR
