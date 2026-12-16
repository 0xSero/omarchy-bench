# Find a shortest dungeon replay through locked doors

Work in `/home/omarchy/src/dungeon-keys`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. Given a rectangular array of map strings, return a shortest move string from S to E. # blocks; . is floor; a..f give reusable keys; A..D and F require the matching key. E is always the exit. Revisiting a cell with different keys is allowed. Resolve equal-length paths by the first differing move in U,L,D,R priority. Return JSON null when unreachable.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
