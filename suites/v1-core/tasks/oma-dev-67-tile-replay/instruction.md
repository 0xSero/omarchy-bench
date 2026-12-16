# Make 2048 replays deterministic across four directions

Work in `/home/omarchy/src/tile-replay`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. Given a square board of nonnegative powers of two (0 means empty) and direction left/right/up/down, apply one slide toward that edge without spawning tiles. Compact before combining equal neighbors, consume both tiles once, then pad with zeros. Return board, score (sum of new merged values for this move) and moved (whether the board changed).

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
