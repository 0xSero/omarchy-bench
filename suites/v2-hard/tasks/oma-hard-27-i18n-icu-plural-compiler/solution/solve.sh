#!/bin/bash
set -eu
cd /home/omarchy/i18n-icu-plural-compiler
git apply --whitespace=nowarn - <<'REPAIR'
--- a/parser.py
+++ b/parser.py
@@ -109,11 +109,8 @@
             if key in cases:
                 raise ValueError("duplicate selector")
             self.must("{")
-            end = self.s.find("}", self.i)
-            if end < 0:
-                raise ValueError("unfinished selector")
-            cases[key] = Parser(self.s[self.i : end]).parse()
-            self.i = end + 1
+            cases[key] = self.message()
+            self.must("}")
             self.spaces()
         if "other" not in cases:
             raise ValueError("missing other branch")
--- a/locales.py
+++ b/locales.py
@@ -7,7 +7,7 @@
 
 def lookup(catalog, locale, key):
     for candidate in chain(locale):
-        if catalog.get(candidate, {}).get(key):
+        if key in catalog.get(candidate, {}):
             return candidate, catalog[candidate][key]
     raise KeyError(key)
 
@@ -22,7 +22,7 @@
     if lang == "pl":
         if n == 1:
             return "one"
-        if 2 <= n % 10 <= 4 and not 12 <= n <= 14:
+        if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
             return "few"
         return "many"
     return "one" if n == 1 else "other"
--- a/formatter.py
+++ b/formatter.py
@@ -22,11 +22,11 @@
             if type(value) is not int or value < 0:
                 raise ValueError("plural needs nonnegative integer")
             inner = value - node.offset
-            exact = f"={inner}"
+            exact = f"={value}"
             selector = exact if exact in node.cases else category(locale, inner)
-        branch = node.cases.get(selector, node.cases["other"])
-        rendered = format_nodes(branch, args, locale)
         out.append(
-            rendered.replace("#", str(inner)) if node.kind == "plural" else rendered
+            format_nodes(
+                node.cases.get(selector, node.cases["other"]), args, locale, inner
+            )
         )
     return "".join(out)
REPAIR
