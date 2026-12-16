# Uninstall leaves a branded boot menu and an interrupted apply loses the old lock theme

After swapping lock themes, startup still uses Plymouth settings. Uninstall
leaves boot entries behind and sometimes erases a pre-existing user config.
A power cut midway through an update can leave old and new artifacts mixed.

All boot paths here live below the session's mock root. apply(theme) publishes
UTF-8 files splash/theme.conf, lock/theme.conf, limine/drop-ins/90-lock.conf
and limine/entries/lock.conf. Their exact content is "# lock-explorer\n"
followed by a compact JSON object with the single key theme and a final LF
(non-ASCII literal). Treat theme as opaque text. Do not write Plymouth.
Preserve the original bytes or absence of each path on first install, across
all subsequent updates. uninstall restores those originals and returns true;
on an already clean system it is harmless. Installed metadata is install.json.
status returns the installed theme or null; apply returns the theme.

For interrupted legacy uninstalls, remove leftover files at the four managed
paths and plymouth/lock-explorer.conf only if marked by the exact ownership
header and not restored from the install record. Leave foreign files and
sibling drop-ins alone. All requests can follow a power loss. The simulated
filesystem accepts a cut_after field on apply/uninstall: terminate at its
numbered (1..4) managed-file boundary with exit 73. The next request must first
restore the exact pre-operation state and metadata, then run normally. Recovery
must be repeatable, and concurrent operations must produce one coherent result.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
