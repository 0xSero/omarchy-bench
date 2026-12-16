#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/project
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/docs/usage/TEXT_PROCESSING.md b/docs/usage/TEXT_PROCESSING.md
index c840e3c..315ac9c 100644
--- a/docs/usage/TEXT_PROCESSING.md
+++ b/docs/usage/TEXT_PROCESSING.md
@@ -140,16 +140,20 @@ Everyday words need « insérer » first. Names of punctuation stand alone.
 
 **Brackets:**
 
-- « ouvrir la parenthèse » or « parenthèse ouvrante » → "("
-- « fermer la parenthèse » or « parenthèse fermante » → ")"
+- « ouvrir la parenthèse », « ouvrez la parenthèse » or « parenthèse ouvrante » → "("
+- « fermer la parenthèse », « fermez la parenthèse » or « parenthèse fermante » → ")"
 - « crochet ouvrant » or « ouvrir le crochet » → "["
 - « crochet fermant » or « fermer le crochet » → "]"
 
 **Special commands:**
 
 - « retour à la ligne » → new line
+- « nouveau paragraphe » → two new lines
 - « tiret espace » or « tiret du six espace » → "- " list marker
 
+Both break commands work on their own, including at the end of a dictation.
+The next line starts without an extra space.
+
 Case and apostrophe style don't matter. A space goes before "?", "!", ":" and ";".
 
 « Pistes insérer deux points retour à la ligne tiret espace vérifier la source » yields:
@@ -171,7 +175,8 @@ Add your own commands with [word overrides](#word-overrides). They replace prose
 
 ## Trailing space
 
-Each transcription is followed by a space so the next word you type doesn't collide with it:
+A transcription can be followed by a space so the next word you type doesn't
+collide with it. A final spoken line or paragraph break gets no extra space:
 
 ```jsonc
 {
diff --git a/lib/src/text_injector.py b/lib/src/text_injector.py
index b31b95b..9ee3701 100644
--- a/lib/src/text_injector.py
+++ b/lib/src/text_injector.py
@@ -1693,18 +1693,17 @@ except Exception:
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
@@ -1725,8 +1724,7 @@ except Exception:
     def _stream_holdback(self, words: List[str], final: bool = False, *, context=None) -> int:
         """How many trailing words to hold for the next chunk.
 
-        A trailing "new line" is always held, to start the next chunk; if
-        nothing follows it, it's dropped like any trailing newline. Unless
+        A trailing line break command is held to start the next chunk. Unless
         `final`, so is any tail that could still grow into a multi-word phrase
         that preprocessing rewrites (spoken commands, word overrides, filler).
         """
@@ -1760,12 +1758,11 @@ except Exception:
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
@@ -1816,12 +1813,11 @@ except Exception:
             log("No text to inject (empty or whitespace)")
             return InjectionOutcome.SKIPPED
 
-        # Preprocess; also trim trailing newlines (avoid unwanted Enter)
-        processed_text = self._preprocess_text(text, context=context).rstrip("\r\n")
+        processed_text = self._preprocess_text(text, context=context)
         # Filtering can empty a transcript outright -- an utterance that was
         # nothing but filler words. Pasting the trailing space alone is worse
         # than pasting nothing.
-        if not processed_text.strip():
+        if not processed_text:
             log("No text to inject (empty after preprocessing)")
             return InjectionOutcome.SKIPPED
         hook_result = self._run_post_transcription_hook(processed_text)
@@ -1861,6 +1857,8 @@ except Exception:
         word; in CJK it is a stray character. "auto" decides from the final
         character alone, true/false override it.
         """
+        if text.endswith('\n'):
+            return False
         setting = 'auto'
         if self.config_manager:
             setting = self.config_manager.get_setting('append_trailing_space', 'auto')
diff --git a/lib/src/text_processing.py b/lib/src/text_processing.py
index 1e935e5..f3a7501 100644
--- a/lib/src/text_processing.py
+++ b/lib/src/text_processing.py
@@ -61,10 +61,11 @@ class CommandProfile:
     replacements: tuple
     line_breaks: tuple
     space_before: str = ''
+    preserve_edge_breaks: bool = False
 
     @property
     def phrases(self):
-        return self.line_breaks + tuple(command for command, _ in self.replacements)
+        return tuple(command for command, _ in self.line_breaks + self.replacements)
 
 
 def _prefixed(prefix, commands):
@@ -80,7 +81,9 @@ _FRENCH_REPLACEMENTS = (
     ('crochet ouvrant', '['), ('ouvrir le crochet', '['),
     ('crochet fermant', ']'), ('fermer le crochet', ']'),
     ('parenthèse ouvrante', '('), ('ouvrir la parenthèse', '('),
+    ('ouvrez la parenthèse', '('),
     ('parenthèse fermante', ')'), ('fermer la parenthèse', ')'),
+    ('fermez la parenthèse', ')'),
 ) + _prefixed('insérer', (
     ('un point', '.'), ('une virgule', ','),
     ('deux points', ':'), ('2 points', ':'),
@@ -91,9 +94,10 @@ _FRENCH_REPLACEMENTS = (
 )
 
 _PROFILES = {
-    'en': CommandProfile('en', _SPOKEN_REPLACEMENTS, ('new line',)),
+    'en': CommandProfile('en', _SPOKEN_REPLACEMENTS, (('new line', '\n'),)),
     'fr': CommandProfile('fr', _FRENCH_REPLACEMENTS,
-                         ('retour à la ligne', 'retour a la ligne'), '?!:;'),
+                         (('retour à la ligne', '\n'), ('retour a la ligne', '\n'),
+                          ('nouveau paragraphe', '\n\n')), '?!:;', preserve_edge_breaks=True),
 }
 
 
@@ -133,7 +137,7 @@ def phrase_word(word):
 
 def line_break_length(words, profile):
     if profile is not None:
-        for phrase in profile.line_breaks:
+        for phrase, _ in profile.line_breaks:
             tokens = tuple(phrase_word(w) for w in phrase.split())
             if tuple(phrase_word(w) for w in words[:len(tokens)]) == tokens:
                 return len(tokens)
@@ -153,14 +157,18 @@ def preprocess_text(text: str, config_manager=None, *, context=None) -> str:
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
@@ -194,19 +202,26 @@ def preprocess_text(text: str, config_manager=None, *, context=None) -> str:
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
diff --git a/share/config.schema.json b/share/config.schema.json
index 3f087c5..42d345d 100644
--- a/share/config.schema.json
+++ b/share/config.schema.json
@@ -181,7 +181,7 @@
       "type": ["boolean", "string"],
       "enum": [true, false, "auto"],
       "default": "auto",
-      "description": "Append a space after each transcription: true always, false never, 'auto' skips it when the text ends in a CJK character"
+      "description": "Append a space after each transcription: true on, false off, 'auto' skips it when the text ends in a CJK character. A final spoken line break never gets a trailing space."
     },
     "whisper_prompt": {
       "type": "string",
diff --git a/tests/test_text_injector_injection.py b/tests/test_text_injector_injection.py
index dbf59da..c7138cb 100644
--- a/tests/test_text_injector_injection.py
+++ b/tests/test_text_injector_injection.py
@@ -1905,7 +1905,7 @@ class SpokenPunctuationPreprocessingTests(unittest.TestCase):
         config = ConfigStub({"language": "fr"})
         cases = {
             "Pistes insérer deux points retour à la ligne tiret espace vérifier.": "Pistes :\n- vérifier.",
-            "Retour à la ligne. Titre": "Titre",
+            "Retour à la ligne. Titre": "\nTitre",
             "Un document insérer une virgule une photo insérer un point": "Un document, une photo.",
             "Prêt. Insérer un point.": "Prêt.",
             "On confirme point d’interrogation": "On confirme ?",
diff --git a/tests/test_text_processing_languages.py b/tests/test_text_processing_languages.py
index 53c7f32..dd887be 100644
--- a/tests/test_text_processing_languages.py
+++ b/tests/test_text_processing_languages.py
@@ -86,6 +86,11 @@ class ProcessingLanguageTests(unittest.TestCase):
             ('Titre: insérer deux points: suite', 'Titre : suite'),
             ('Attends… points de suspension… ensuite', 'Attends… ensuite'),
             ('Titre retour a la ligne. Tiret espace. lire', 'Titre\n- lire'),
+            ('Titre nouveau paragraphe. Suite.', 'Titre\n\nSuite.'),
+            ('Titre nouveau paragraphe, Suite.', 'Titre\n\nSuite.'),
+            ('Ouvrez la parenthèse, exemple, fermez la parenthèse, suite', '(exemple), suite'),
+            ('Ouvrez la parenthèse.', '('),
+            ('Fermez la parenthèse.', ')'),
             ('Un point d’interrogation', 'Un ?'),
             ('Un point d\'interrogation', 'Un ?'),
             ('TIRET DU SIX ESPACE.', '-'),
@@ -111,6 +116,22 @@ class ProcessingLanguageTests(unittest.TestCase):
                     expected = ('changed' if stdout else '-') + (' ' if setting is not False else '')
                     paste.assert_called_once_with(expected, retain=True)
 
+    def test_french_spoken_edge_breaks_reach_the_clipboard_without_a_space(self):
+        for setting in ('auto', False, True):
+            for spoken, expected in (
+                ('retour à la ligne', '\n'),
+                ('Nouveau paragraphe.', '\n\n'),
+                ('titre nouveau paragraphe', 'titre\n\n'),
+            ):
+                with self.subTest(setting=setting, spoken=spoken):
+                    injector = make_injector()
+                    injector.config_manager = ConfigStub({'language': 'fr',
+                                                          'append_trailing_space': setting})
+                    with mock.patch.object(injector, '_inject_via_clipboard_and_hotkey',
+                                           return_value=True) as paste:
+                        self.assertEqual(injector.inject_text(spoken), InjectionOutcome.INJECTED)
+                    paste.assert_called_once_with(expected, retain=True)
+
 
 class FrenchStreamTests(unittest.TestCase):
     def _stream(self, chunks, settings=None, context=None, cancel=False):
@@ -165,11 +186,13 @@ class FrenchStreamTests(unittest.TestCase):
             for chunks, expected in (
                 (['tiret', 'espace'], '-'),
                 (['titre retour à', 'la ligne tiret', 'espace lire'], 'titre\n- lire'),
-                (['titre retour à la ligne'], 'titre'),
+                (['titre retour à la ligne'], 'titre\n'),
+                (['nouveau', 'paragraphe'], '\n\n'),
+                (['titre', 'nouveau paragraphe', 'suite'], 'titre\n\nsuite'),
             ):
                 with self.subTest(setting=setting, chunks=chunks):
                     actual, retained = self._stream(chunks, {'append_trailing_space': setting})
-                    if setting is not False and not expected.endswith(' '):
+                    if setting is not False and not expected.endswith((' ', '\n')):
                         expected += ' '
                     self.assertEqual(actual, expected)
                     self.assertEqual(retained, expected)
UPSTREAM_PATCH
