# Enabled Quattro widgets go missing after rebuilding the bar

Quattro says a widget is enabled but the bar has no instance. Older profiles
also lose every registered-but-unplaced widget when the shell compiles them.
A typo in placement can leave the entire shell config unreadable.

shell.json contains enabled (ordered widget ids), sections (ordered id arrays),
and unrelated settings. plugins.json maps each id to its installed plugin
directory. enable(id, optional section) returns the effective section and
succeeds only for a valid installed bar-widget with a matching manifest id.
Apply the distribution's omarchy-plugin-validate acceptance rules for the
whole plugin. Preserve all unrelated settings, enabled order and placements.
Already mounted means idempotent (including inode); explicitly requesting
another section for an existing mount is an error. Registered but unmounted
means append to the requested section, else manifest barWidget.defaultSection,
else right. New ids append to enabled. Valid sections in bar order are left,
centerBegin, center, centerEnd, tray and right.

compile returns a map with all six sections. Include unplaced enabled ids at
their default locations after existing placements in enabled order, without
editing shell.json. Invalid sections, repeated registrations, duplicate
placements, or placements of disabled ids are errors, never partial writes.
The configuration is a single atomic commit across concurrent clients.
For the filesystem fault simulator, a preexisting reject-commit marker in the
session directory denotes a failed write: enable must fail with all previous
bytes intact when a commit is needed. A later retry is safe.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
