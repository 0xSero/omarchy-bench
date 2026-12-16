# Opening the GPU bar drains the battery while the discrete card sleeps

On hybrid laptops, opening the status bar wakes a sleeping NVIDIA adapter.
A dock with a second card makes one adapter's sample appear under the other's
address. Reopening the panel during resume floods the driver with queries.

poll supplies integer now (monotonic milliseconds) and returns an object keyed
by PCI address. The sys/bus/pci/devices tree under the session root is the
kernel fixture. Only NVIDIA (10de) display controllers (PCI base class 03)
belong in the result. Each row has state and watts. An unreadable or non-active
runtime_status is idle. Idle rows retain the most recent good watts, initially
null, and must cause zero driver calls. An adapter needs 200ms of uninterrupted
observed active time before its first query after attach or idle. During that
window state is warming. Once warm, state is active. Attempt at most one query
per address every 1000ms while continuously active, including failed queries.
After a new wake the 200ms warmup starts afresh. A missing or malformed sample
leaves last good watts intact. Forget detached cards. The bundled nvidia-smi
adapter logs actual driver invocations and must be used for fresh readings.
Repeated and concurrent panel polls at the same timestamp are a single sample
opportunity. State survives daemon restart.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
