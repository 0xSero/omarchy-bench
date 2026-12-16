# Lock pieces and compact cleared Tetris rows

Work in `/home/omarchy/src/tetromino-lock`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. The board is an array of equal-width strings (. empty, # filled), top to bottom. Piece cells are four distinct absolute [row,col] coordinates at lock time. If any cell is outside or occupied, return the original board, cleared=0 and status="blocked". Otherwise fill all four, remove every full row simultaneously, prepend the same number of empty rows and return board, cleared and status="locked".

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
