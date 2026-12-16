# Fractional scaling sends the bar into a rewrite loop

On a 125% laptop the settings bridge keeps waking itself and the bar changes
order at login. External edits occasionally disappear when a backup utility
restores the modification time. A reader once saw half a document.

The existing shell.json document has scale, widgets (an ordered array of
strings, repetitions allowed), and arbitrary extension data. A notify request
implements one watcher delivery. It returns {"changed":BOOL,"config":OBJECT}.
A valid scale is a positive finite JSON number or decimal string in [0.50,4.00].
The bar renders in 0.05 increments, nearest with exact ties upward, stored as
a JSON number. The canonical disk form is UTF-8 compact JSON, object keys
sorted recursively, non-ASCII characters literal, and a single final LF.
External edits must be consumed even if their length and mtime match the last
delivery, including when watch.json is truncated after a restore. A canonical document generates no write, including after restart
and under duplicate notifications. A real rewrite replaces the inode atomically.
A patch request carries a fields object and merges its top-level keys, preserving
unmentioned fields and serialized concurrent edits. Reject invalid input without
altering the document, including malformed JSON and invalid widget lists.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
