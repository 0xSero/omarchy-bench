# Restore pinned and recent entries in a command menu

Work in `/home/omarchy/.config/omarchy/plugins/workshop.recent-menu`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. The snapshot contains installed (unique IDs), pins and launches (oldest first), plus a nonnegative limit. Return installed pins first in pin order, then installed launches newest first. Show each ID once, omit unreferenced apps, and apply the limit to the combined list. Preserve the plugin ID workshop.recent-menu, its menu entry point and the public QML interface (inputFile, refresh(), result). Its manifest must pass omarchy-plugin-validate.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
