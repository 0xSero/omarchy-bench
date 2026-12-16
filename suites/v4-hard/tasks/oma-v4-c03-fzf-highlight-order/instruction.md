In fzf's file picker the highlighted letters can change when I reorder the input list. Searching for `co/` in `core_color/view/server.txt` shows it: put `completion/keybinding/client/handler/writer_index.txt` before the file, then try the file on its own.

The same query and candidate should have the same score, match extent, and highlighted character positions regardless of which entries the picker has processed. Please keep the existing tie choices for fresh searches, including when searching backwards.
