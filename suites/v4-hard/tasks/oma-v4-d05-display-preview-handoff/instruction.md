Start a display preview from the TUI and interrupt its connection briefly. The desktop correctly offers to keep or revert the abandoned preview, but when the TUI reconnects its own confirmation is covered by a stale one. Keep then produces an ownership error. The panel and the shell confirmation should both yield when the original client returns, while still allowing a preview they started or are already settling to finish.

The installed project is in `/home/omarchy/project`.
