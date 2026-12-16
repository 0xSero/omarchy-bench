# Audit relative links in a portable Markdown notebook

Work in `/home/omarchy/src/notebook-links`. Run `python3 audit.py NOTEBOOK`. Recursively scan *.md files. Inspect inline links [label](target), one-line, nonempty targets without raw whitespace, parentheses or title attributes. Ignore image links, lines inside triple-backtick fences (toggle on a line starting with three backticks), links starting / or #, and those with a URL scheme. Strip the first query or fragment then percent-decode the path. Resolve relative to the source file; a target is broken if it is outside NOTEBOOK or is not a regular file. Report each broken occurrence as {"source":root-relative POSIX path,"line":1-based line,"target":original target}, sorted by source then line, left-to-right for ties. Always exit 0 for a completed audit.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
