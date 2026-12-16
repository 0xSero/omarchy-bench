# Overlay crash leaves the desktop keyboard captured

After a cast overlay dies the desktop can still be in cast mode with Super held.
A double tap can also create two live overlays, and closing an older one can
dismiss a newer capture. Other shortcuts must work again without restarting the shell.

The hotkey invokes {"op":"toggle","session":LABEL} in a dedicated foreground
process. On admission its PID and exact session become the owner in status
(null when free). It holds until a matching close, caller termination, or crash.
A competing toggle fails promptly without touching the compositor. close accepts
session and returns true only for the current owner's label. Idle/stale closes
return false. An admitted request returns true on normal dismissal. The session
label is opaque. The compositor adapter's on-disk state and dispatch history are
the shell's source of observations. Each capture enters cast and holds SUPER,
then releases SUPER and returns to reset exactly once, in that order. Following
SIGKILL, recovery must finish within two seconds even with no incoming requests.
Repeated idle closes and an old supervisor must leave the next session alone.
The compositor test interface can hold an in-flight dispatch: dispatch-gate.json
contains [kind,value], dispatch-entered.json signals entry, and removing the
gate permits delivery. Killing a launcher during delivery must recover any keys
or submap actually applied, including dispatches that finish after the kill.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
