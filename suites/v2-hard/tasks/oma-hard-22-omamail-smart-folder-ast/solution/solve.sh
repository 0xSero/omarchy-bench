#!/bin/bash
set -eu
cd /home/omarchy/omamail-smart-folder-ast
git apply --whitespace=nowarn - <<'REPAIR'
--- a/query.py
+++ b/query.py
@@ -35,14 +35,15 @@
         return False
 
     def expression(self):
+        node = self.conjunction()
+        while self.accept("OR"):
+            node = ("or", node, self.conjunction())
+        return node
+
+    def conjunction(self):
         node = self.factor()
-        while self.pos < len(self.tokens):
-            if self.accept("AND"):
-                node = ("and", node, self.factor())
-            elif self.accept("OR"):
-                node = ("or", node, self.factor())
-            else:
-                break
+        while self.accept("AND"):
+            node = ("and", node, self.factor())
         return node
 
     def factor(self):
--- a/mimeio.py
+++ b/mimeio.py
@@ -26,7 +26,7 @@
         elif part.get_content_type() == "text/plain":
             body.append(str(part.get_content()))
     return dict(
-        sender=next((v for k, v in msg.raw_items() if k.lower() == "from"), ""),
+        sender=str(msg.get("from", "")),
         subject=str(msg.get("subject", "")),
         date=date,
         body="\n".join(body),
--- a/indexer.py
+++ b/indexer.py
@@ -20,7 +20,7 @@
                         continue
                     key = path.relative_to(root).as_posix()
                     st = path.stat()
-                    stamp = str(st.st_size)
+                    stamp = str((st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns))
                     prev = old.pop(key, None)
                     if prev and prev[0] == stamp:
                         doc = json.loads(prev[1])
--- a/attachments.py
+++ b/attachments.py
@@ -24,7 +24,5 @@
                 names.append(candidate.name)
                 break
             except FileExistsError:
-                if candidate.is_file():
-                    names.append(candidate.name)
-                break
+                n += 1
     return names
REPAIR
