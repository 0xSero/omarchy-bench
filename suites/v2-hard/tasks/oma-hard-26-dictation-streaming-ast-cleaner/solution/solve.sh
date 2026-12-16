#!/bin/bash
set -eu
cd /home/omarchy/dictation-streaming-ast-cleaner
git apply --whitespace=nowarn - <<'REPAIR'
--- a/words.py
+++ b/words.py
@@ -36,8 +36,8 @@
 
 
 def align(old, new):
-    a = new[0].start
-    b = new[-1].end
+    a = old[0].start
+    b = old[-1].end
     m = len(new)
     return [
         Word(w.text, a + (b - a) * i // m, a + (b - a) * (i + 1) // m, w.literal)
--- a/grammar.py
+++ b/grammar.py
@@ -23,7 +23,7 @@
     while i < len(words):
         if has(words, i, ("code", "mode")):
             start = i + 2
-            end = locate(words, start, ("end",))
+            end = locate(words, start, ("end", "code"))
             if end < len(words):
                 yield "literal", words[start:end]
                 i = end + 2
--- a/transcript.py
+++ b/transcript.py
@@ -15,7 +15,7 @@
 
     def change(self, old, new):
         key = [w.text.casefold() for w in old]
-        for i in range(len(self.current) - len(old) + 1):
+        for i in reversed(range(len(self.current) - len(old) + 1)):
             span = self.current[i : i + len(old)]
             if (
                 not any(w.literal for w in span)
@@ -39,9 +39,8 @@
             elif kind == "undo":
                 if self.current:
                     self.current = []
-                else:
-                    # Remove the punctuation boundary and reopen the sentence for editing.
-                    self.current = self.sentences.pop()[0] if self.sentences else []
+                elif self.sentences:
+                    self.sentences.pop()
             else:
                 self.commit("?" if kind == "question" else ".", kind == "paragraph")
         self.commit()
REPAIR
