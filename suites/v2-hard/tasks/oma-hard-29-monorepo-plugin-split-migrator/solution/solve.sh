#!/bin/bash
set -eu
cd /home/omarchy/monorepo-plugin-split-migrator
git apply --whitespace=nowarn - <<'REPAIR'
--- a/gitio.py
+++ b/gitio.py
@@ -34,4 +34,4 @@
             if record:
                 info, path = record.split(b"\t", 1)
                 mode, kind, oid = info.decode().split()
-                yield "100644", kind, oid, path.decode()[len(prefix) + 1 :]
+                yield mode, kind, oid, path.decode()[len(prefix) + 1 :]
--- a/tree.py
+++ b/tree.py
@@ -10,9 +10,7 @@
         return data
     manifest["entryPoints"] = updated
     return (
-        json.dumps(
-            manifest, sort_keys=True, ensure_ascii=False, separators=(", ", ": ")
-        )
+        json.dumps(manifest, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
         + "\n"
     ).encode()
 
--- a/history.py
+++ b/history.py
@@ -21,11 +21,11 @@
         parents, metadata, message = headers(src.read("commit", rev))
         parents = list(
             dict.fromkeys(projected[p] for p in parents if projected[p] is not None)
-        )[:1]
+        )
         tree, present = project_tree(src, dst, rev, prefix, blobs)
         if not parents and not present:
             head = None
-        elif len(parents) == 1 and trees[parents[0]] == tree and present is False:
+        elif len(parents) == 1 and trees[parents[0]] == tree:
             head = parents[0]
         else:
             lines = (
REPAIR
