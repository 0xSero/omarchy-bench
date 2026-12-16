# Rapid theme reloads exhaust inotify descriptors before the shell is ready

On installations with 15+ plugins the startup indicator disappears while
slow plugins still boot. Rapid theme saves eventually exhaust the descriptor
budget. After an interrupted restart an old ready.lock sometimes survives
and the next shell advertises itself before any widget is available.

The session simulator exercises the production lifecycle without wall-clock
sleeps. plugins.json maps opaque ids to nonnegative boot delays in ms.
reload(now) queues a theme change. tick(now) advances the simulated scheduler.
Both return {generation,phase,ready}, where phase is idle, queued, booting,
or ready, and ready lists fully booted ids in installation order. All now
values are monotonic integer milliseconds; calls sharing a timestamp may race.
A reload burst starts exactly one generation on the first tick at least 50ms
after its last notification. Snapshot installed plugins at generation start.
While queued, ready is empty. After starting, each plugin becomes ready at
start+delay; ready.lock contains the decimal generation only while the whole
current generation is ready. Remove stale lock contents on recovery.

processes.json models watcher groups. Every plugin needs a wrapper (one FD)
and inotify reader (two FDs) in its own group. All supervisor-owned groups,
including orphan readers from interrupted restarts, must be retired on the
next generation. Preserve unrelated groups. capacity.json holds the total
FD limit (default 256). If a new generation cannot fit, tick fails, leaves
the prior process table intact, and keeps the request queued for later retry.
Persistent state must tolerate new clients and duplicate ticks at the same time.

The installed plugin is in /home/omarchy/market-plugin. Its public adapter accepts
one JSON request as an argument or a JSON-lines stream on stdin. Select a session
directory with --root DIR. The default session includes an example installation
and panel-events.jsonl under ~/.local/state/market-plugin. Replies have ok and result on success, or ok=false and
error on failure. A stream continues after a bad request and exits nonzero if any
request failed. Existing panel protocol and ping behavior must keep working. Runs
are offline. Keep the system-owned /usr/share/omarchy tree intact.
