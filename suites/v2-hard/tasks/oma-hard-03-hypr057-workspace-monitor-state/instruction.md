# Dock replay loses the console workspace and pins the laptop to VGA

A dock unplug and compositor restart leave Station showing the wrong console
workspace. The built-in screen can stay at the emergency resolution even when
its preferred mode returns. The event feed is replayable and events can arrive
in overlapping or out-of-order batches from the panel and hotplug listener.

apply accepts events, an array of records with positive seq and kind. workspaces
carries items (Hyprland workspace objects). Its view lists normal numeric ids as
strings and special workspaces by full special:NAME, even when id is absent or
negative. Preserve input order, first occurrence, and skip unusable items.
monitor carries name, connected, modes (ordered strings) and preferred. Keep
the last non-800x600 preference independently for each connector. A connected
screen uses its remembered preference if available, else the first available
non-emergency mode, else 800x600. A newly advertised non-emergency preferred
mode replaces the remembered one only when it is available. Disconnected
screens report null. view and apply return {"seq":N,"workspaces":[...],
"outputs":{connector:mode_or_null}}.

Commit only a contiguous prefix starting at 1. Buffer gaps durably, ignore
already-committed duplicates, and keep the first buffered payload for a sequence.
The retained events.json is the authoritative object keyed by decimal sequence.
The derived view may be missing, corrupt, or older after an interrupted refresh.
A fresh view request must reconstruct it from accepted input. Reject an unknown
event kind before persisting any part of that batch.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
