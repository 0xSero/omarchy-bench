# Repair Minesweeper flood reveal and flag handling

Work in `/home/omarchy/src/mine-reveal`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. Input grid is an array of equal-length strings using "." and "*"; flags is a list of [row,col] coordinates. Click is one in-bounds [row,col]. Return {"hit":boolean,"shown":[[row,col,adjacentMineCount],...]}. A flagged click reveals nothing. A mine click sets hit true and reveals nothing. For a safe click reveal it; only cells with zero adjacent mines expand to all unflagged safe neighbors (8 directions). Flags block traversal. Sort revealed coordinates row-major.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
