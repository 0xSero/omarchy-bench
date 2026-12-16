# Resolve catalog fallbacks for offline translation prompts

Work in `/home/omarchy/src/locale-fallback`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. Input contains locale, keys (ordered) and catalogs keyed by normalized tags such as pt-BR. For this tool accept language[_REGION][.codeset][@modifier] or hyphen in place of underscore. Ignore codeset and modifier, lowercase language, uppercase region. Look up each key independently in regional, language and en order (skip duplicate candidates). An explicitly empty translation is valid. For an absent key use the key itself. Emit a list of translated strings in the given order; preserve repetitions and placeholders verbatim.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
