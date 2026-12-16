#!/bin/bash
set -eu
cd /home/omarchy/time-machine-dedup-backup
git apply --whitespace=nowarn - <<'REPAIR'
--- a/objects.py
+++ b/objects.py
@@ -26,7 +26,7 @@
 
     def read(self, key):
         block = (self.path / key).read_bytes()
-        if len(key) != 64:
+        if digest(block) != key:
             raise ValueError("damaged object " + key)
         return block
 
--- a/policy.py
+++ b/policy.py
@@ -8,12 +8,13 @@
 def retention(keys, limits):
     if len(limits) != 3 or min(limits) < 0:
         raise ValueError("invalid retention")
-    seen = set()
-    latest = sorted(keys, reverse=True)
-    for count, bucket in zip(limits, ("%Y-%m-%dT%H", "%Y-%m-%d", "%Y-%W")):
-        representatives = {}
-        for key in latest[:count]:
-            label = timestamp(key).strftime(bucket)
-            representatives.setdefault(label, key)
-        seen.update(representatives.values())
-    return seen
+    keep = set()
+    seen = [set() for _ in limits]
+    for key in sorted(keys, reverse=True):
+        t = timestamp(key)
+        periods = (t.replace(minute=0, second=0), t.date(), tuple(t.isocalendar()[:2]))
+        for s, period, n in zip(seen, periods, limits):
+            if len(s) < n and period not in s:
+                s.add(period)
+                keep.add(key)
+    return keep
--- a/catalog.py
+++ b/catalog.py
@@ -14,8 +14,7 @@
         fcntl.flock(self.lock, fcntl.LOCK_EX)
         self.objects = Objects(self.root / "objects")
         self.rows = json.loads(self.index.read_text()) if self.index.exists() else {}
-        if not self.rows:
-            self.objects.collect(self.refs())
+        self.objects.collect(self.refs())
         return self
 
     def __exit__(self, *exc):
@@ -32,5 +31,5 @@
         refs = Counter()
         for files in self.rows.values():
             for seq in files.values():
-                refs.update(set(seq))
+                refs.update(seq)
         return refs
REPAIR
