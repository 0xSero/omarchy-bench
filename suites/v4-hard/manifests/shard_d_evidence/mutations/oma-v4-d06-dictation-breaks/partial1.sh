#!/usr/bin/env bash
# Recognize both French breaks but keep stripping trailing breaks from a batch paste.
set -euo pipefail
cd /home/omarchy/project
git apply --whitespace=nowarn - <<'PARTIAL_REPAIR'
--- a/lib/src/text_processing.py
+++ b/lib/src/text_processing.py
@@ -61,10 +61,11 @@
     replacements: tuple
     line_breaks: tuple
     space_before: str = ''
+    preserve_edge_breaks: bool = False
 
     @property
     def phrases(self):
-        return self.line_breaks + tuple(command for command, _ in self.replacements)
+        return tuple(command for command, _ in self.line_breaks + self.replacements)
 
 
 def _prefixed(prefix, commands):
@@ -80,7 +81,9 @@
     ('crochet ouvrant', '['), ('ouvrir le crochet', '['),
     ('crochet fermant', ']'), ('fermer le crochet', ']'),
     ('parenthèse ouvrante', '('), ('ouvrir la parenthèse', '('),
+    ('ouvrez la parenthèse', '('),
     ('parenthèse fermante', ')'), ('fermer la parenthèse', ')'),
+    ('fermez la parenthèse', ')'),
 ) + _prefixed('insérer', (
     ('un point', '.'), ('une virgule', ','),
     ('deux points', ':'), ('2 points', ':'),
@@ -91,9 +94,10 @@
 )
 
 _PROFILES = {
-    'en': CommandProfile('en', _SPOKEN_REPLACEMENTS, ('new line',)),
+    'en': CommandProfile('en', _SPOKEN_REPLACEMENTS, (('new line', '\n'),)),
     'fr': CommandProfile('fr', _FRENCH_REPLACEMENTS,
-                         ('retour à la ligne', 'retour a la ligne'), '?!:;'),
+                         (('retour à la ligne', '\n'), ('retour a la ligne', '\n'),
+                          ('nouveau paragraphe', '\n\n')), '?!:;', preserve_edge_breaks=True),
 }
 
 
@@ -133,7 +137,7 @@
 
 def line_break_length(words, profile):
     if profile is not None:
-        for phrase in profile.line_breaks:
+        for phrase, _ in profile.line_breaks:
             tokens = tuple(phrase_word(w) for w in phrase.split())
             if tuple(phrase_word(w) for w in words[:len(tokens)]) == tokens:
                 return len(tokens)
@@ -153,14 +157,18 @@
     profile = context.profile
     if profile is None:
         return re.sub(r'[ \t]+', ' ', processed).strip()
-    line_break = '|'.join(command_pattern(command) for command in profile.line_breaks)
     replacements = sorted(profile.replacements, key=lambda item: len(item[0]), reverse=True)
 
-    # Recognizers commonly punctuate the spoken command itself.
-    processed = re.sub(
-        rf'\b(?:{line_break})\b(?:[ \t]*[.!?]+)?', '\n', processed,
-        flags=re.IGNORECASE,
-    )
+    # Keep explicitly dictated breaks distinct from whitespace inserted by an
+    # override. A French line or paragraph command can stand on its own.
+    line_marker = '\ue002'
+    break_punctuation = r'[.,:;!?…]' if profile.language == 'fr' else r'[.!?]'
+    for command, breaks in profile.line_breaks:
+        replacement = line_marker * len(breaks) if profile.preserve_edge_breaks else breaks
+        processed = re.sub(
+            rf'\b{command_pattern(command)}\b(?:[ \t]*{break_punctuation}+)?', replacement, processed,
+            flags=re.IGNORECASE,
+        )
 
     # Mark commands before spacing them. Identical literal punctuation touching
     # a command is another rendering of the same requested symbol.
@@ -194,19 +202,26 @@
             # Add separation only before following prose. A different raw
             # punctuation mark is preserved directly beside the spoken one.
             processed = re.sub(
-                rf'{re.escape(marker)}(?=[^\s\ue000)\]}}>,.?!:;。，、！？：；])',
+                rf'{re.escape(marker)}(?=[^\s\ue000\ue002)\]}}>,.?!:;。，、！？：；])',
                 symbol + ' ', processed,
             )
             processed = processed.replace(marker, symbol)
         elif symbol in '([{':
-            processed = re.sub(rf'{re.escape(marker)}[ \t]*', marker, processed)
-            processed = processed.replace(marker, symbol)
+            after = r'[ \t]*[,.]?[ \t]*' if symbol == '(' and profile.language == 'fr' else r'[ \t]*'
+            processed = re.sub(re.escape(marker) + after, symbol, processed)
         elif symbol in ')]}':
-            processed = re.sub(rf'[ \t]*{re.escape(marker)}', marker, processed)
-            processed = processed.replace(marker, symbol)
+            before = r'[ \t]*'
+            if symbol == ')' and profile.language == 'fr':
+                before = r'(?:[ \t]*,)?[ \t]*'
+                # A closing-parenthesis command on its own may pick up a
+                # recognizer period even though nothing follows the bracket.
+                processed = re.sub(rf'^\s*{re.escape(marker)}[ \t]*[.,:;!?…]+\s*$',
+                                   marker, processed)
+            processed = re.sub(before + re.escape(marker), symbol, processed)
         else:
             processed = processed.replace(marker, symbol)
 
-    processed = re.sub(r'[ \t]+', ' ', processed)
-    processed = re.sub(r' *\n *', '\n', processed)
-    return processed.strip()
+    processed = re.sub(r'[ \t]+', ' ', processed).strip()
+    if profile.preserve_edge_breaks:
+        processed = processed.replace(line_marker, '\n')
+    return re.sub(r' *\n *', '\n', processed)
--- a/lib/src/text_injector.py
+++ b/lib/src/text_injector.py
@@ -1693,18 +1693,17 @@
             # Kept for copy-last; never typed into whatever has focus now.
             session.failed = True
             return InjectionOutcome.FAILED
-        # Preprocessing strips a chunk's edges, which would drop the newline
-        # of a "new line" that starts it, so render leading ones here.
+        # Profiles that trim edge breaks still need leading "new line"
+        # commands when a chunk continues an already pasted dictation.
         newlines = 0
         profile = session.context.profile
-        if _config_setting(self.config_manager, 'symbol_replacements', True):
+        if (profile is not None and not profile.preserve_edge_breaks
+                and _config_setting(self.config_manager, 'symbol_replacements', True)):
             while (length := line_break_length(words, profile)):
                 words = words[length:]
                 newlines += 1
         processed = self._preprocess_text(' '.join(words), context=session.context)
         if not processed:
-            # Includes a "new line" with nothing after it: like the trailing
-            # newline inject_text trims, it would only act as Enter.
             return InjectionOutcome.INJECTED
         processed = '\n' * newlines + processed
         if (
@@ -1725,8 +1724,7 @@
     def _stream_holdback(self, words: List[str], final: bool = False, *, context=None) -> int:
         """How many trailing words to hold for the next chunk.
 
-        A trailing "new line" is always held, to start the next chunk; if
-        nothing follows it, it's dropped like any trailing newline. Unless
+        A trailing line break command is held to start the next chunk. Unless
         `final`, so is any tail that could still grow into a multi-word phrase
         that preprocessing rewrites (spoken commands, word overrides, filler).
         """
@@ -1760,12 +1758,11 @@
                         # overlapping command until their match is known.
                         longest = max(longest, k, complete)
                         break
-        # Keep the whole trailing run, including before an unfinished phrase:
-        # preprocessing strips every newline left at the end of a chunk.
+        # Keep the whole trailing run, including before an unfinished phrase.
         if symbols and profile is not None:
             end = len(tail) - longest
             while end:
-                length = next((len(phrase.split()) for phrase in profile.line_breaks
+                length = next((len(phrase.split()) for phrase, _ in profile.line_breaks
                                if end >= len(phrase.split()) and
                                line_break_length(words[end - len(phrase.split()):end], profile)), 0)
                 if not length:
@@ -1816,12 +1813,11 @@
             log("No text to inject (empty or whitespace)")
             return InjectionOutcome.SKIPPED
 
-        # Preprocess; also trim trailing newlines (avoid unwanted Enter)
-        processed_text = self._preprocess_text(text, context=context).rstrip("\r\n")
+        processed_text = self._preprocess_text(text, context=context).rstrip('\r\n')
         # Filtering can empty a transcript outright -- an utterance that was
         # nothing but filler words. Pasting the trailing space alone is worse
         # than pasting nothing.
-        if not processed_text.strip():
+        if not processed_text:
             log("No text to inject (empty after preprocessing)")
             return InjectionOutcome.SKIPPED
         hook_result = self._run_post_transcription_hook(processed_text)
@@ -1861,6 +1857,8 @@
         word; in CJK it is a stray character. "auto" decides from the final
         character alone, true/false override it.
         """
+        if text.endswith('\n'):
+            return False
         setting = 'auto'
         if self.config_manager:
             setting = self.config_manager.get_setting('append_trailing_space', 'auto')
PARTIAL_REPAIR
