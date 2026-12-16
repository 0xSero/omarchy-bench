# Folio launches have no shortcut hint and two panels erase each other’s usage

After the Folio upgrade, folder launches and application-menu clicks no longer
produce hints. Shortcuts that shadow longer chords look conflict-free. Opening
two panels or restarting after a truncated write loses historical usage.

bindings.json is an ordered array of {id,chord,argv}; chord is a nonempty
array of case-sensitive key strokes. hint(argv) returns {matches,conflicts}.
Return matching ids in input order. For each matching id list every other id
whose full chord equals, strictly prefixes, or is strictly prefixed by its chord,
in binding order. Compare whole strokes. Match the launch target, not shell text.
A folder target may use folio or omarchy-launch-files with one path argument.
Paths accept absolute names, $HOME/..., ~/..., or local file:// URIs (empty
host or localhost). Decode percent escapes exactly once; a literal plus is
not a space. Expand HOME from session.json's home field, then normalize dot
segments. Remote file hosts must never match local folders.

gtk-launch ID, omarchy-launch-app ID.desktop and gio launch /path/ID.desktop
denote the same desktop id (extension optional for the first two). All other
argv match only as identical arrays. Never execute the reported launch.
record(event,argv) returns hint's result and increments counts for every match
once per opaque event id, across retries and concurrent clients. stats returns
the counts object. usage.json has counts and seen; its latest good snapshot
must survive client exits. When the primary contains malformed JSON or invalid
counts/seen, preserve its exact bytes once in usage.corrupt.<sha256> and
restore the last good state, or an empty state if no snapshot exists.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
