# Notification history diverges after reconnecting
After a burst of alerts, the panel stops repainting. Some applications disappear after reopening the panel, and desktop markup shows up as formatting in the history. Repair the local notification service. The line-delimited JSON-RPC 2.0 API and the bundled client are used by both the panel and the tray.

`python server.py SOCKET STATE CAPACITY` starts the service. `notify` takes string app/body and optional urgency (low, normal, critical). Return a monotonically increasing integer ID. Only critical notifications are admitted during DND; suppressed notifications return null without consuming IDs. `dnd` takes boolean enabled and survives restarts. `groups` returns app names mapped to their admitted records in oldest-first order, over the most recent CAPACITY records *globally*. Record bodies are plain text encoded for Pango: escape literal &, <, >, leave quotes and Unicode alone.

`subscribe` acknowledges true, then streams one JSON-RPC `event` notification per subsequent admitted record, in ID order. A stalled or disconnected subscriber must not hold up admission, queries or other subscribers; it may be disconnected on overflow. A completed write is durable on immediate process termination. Invalid requests receive an error without poisoning subsequent lines.

The plugin checkout is at `/home/omarchy/notification-center-ipc`. Preserve the existing public interfaces, passing unit tests, and packaged files under `/usr/share/omarchy/`. Run the project offline.
