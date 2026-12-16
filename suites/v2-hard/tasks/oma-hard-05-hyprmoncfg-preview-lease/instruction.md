# The panel claims someone else’s monitor preview and clips Keep

Opening the panel while the monitor TUI previews a profile lets the panel
accept someone else's change. If the TUI disappears, the display stays on
the trial settings. On short screens the action row repeatedly resizes.

The display backend is display.json, an object with profile (default native);
other display properties survive switches. preview(client,profile,ttl_ms)
sets the live profile and returns a fresh opaque token. TTL is 100..10000 ms.
Only one preview may be active. A second preview fails, including from the
same client. status(client) returns profile, pending (boolean), and token
(the current owner's token, otherwise null). keep and cancel take client and
token and return true only for the current unexpired owner. cancel and TTL
expiry restore the prior profile. keep makes the live profile permanent.
An expired preview reverts without client traffic within 500ms after TTL,
even after the originating client exits. Stale timers cannot revert a new
preview. Client and profile names are opaque strings.

layout(available,rows) takes nonnegative pixel height and row count and
returns height, body, footer. Preferred height is 44 + 32*rows, limited by
available pixels. Reserve up to 44px for the footer first. The installed
CompactPanel.qml must expose availableHeight and rowCount inputs, height,
bodyHeight and footerHeight outputs matching that contract after live resize.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
