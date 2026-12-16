# Rebuild notification history after a shell restart

Work in `/home/omarchy/.config/omarchy/plugins/workshop.notification-replay`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. Fold the event array in order. A notify has app, id, body and optional replaces. Remove that app’s existing replaces ID (if supplied) and that app’s existing id, then put the new row first. A close removes only its (app,id). A clear empties the history. Return surviving rows newest first, with only app,id,body. Unknown close/replacement IDs are harmless. Preserve the plugin ID workshop.notification-replay, its service entry point and the public QML interface (inputFile, refresh(), result). Its manifest must pass omarchy-plugin-validate.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
