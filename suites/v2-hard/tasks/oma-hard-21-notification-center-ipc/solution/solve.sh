#!/bin/bash
set -eu
cd /home/omarchy/notification-center-ipc
git apply --whitespace=nowarn - <<'REPAIR'
--- a/journal.py
+++ b/journal.py
@@ -29,7 +29,7 @@
     def append(self, record):
         record = dict(record, id=self.next)
         self.next += 1
-        self.items = (self.items + [record])[: self.capacity]
+        self.items = (self.items + [record])[-self.capacity :]
         self.save()
         return record
 
--- a/protocol.py
+++ b/protocol.py
@@ -34,6 +34,4 @@
         or urgency not in ("low", "normal", "critical")
     ):
         raise ValueError("invalid notification")
-    return dict(
-        app=app, body=body.replace("<", "&lt;").replace(">", "&gt;"), urgency=urgency
-    )
+    return dict(app=app, body=html.escape(body, quote=False), urgency=urgency)
--- a/broker.py
+++ b/broker.py
@@ -19,7 +19,7 @@
         if method != "notify":
             raise KeyError(method)
         record = notification(**params)
-        if self.journal.dnd and self.journal.groups().get(record["app"]) is None:
+        if self.journal.dnd and record["urgency"] != "critical":
             return None
         record = self.journal.append(record)
         packet = encode({"jsonrpc": "2.0", "method": "event", "params": record})
@@ -27,14 +27,15 @@
         return record["id"]
 
     def broadcast(self, packet):
-        # A listener's mailbox retains the most recent desktop state.
-        for queue in self.listeners.values():
-            if queue.full():
-                queue.get_nowait()
-            queue.put_nowait(packet)
+        for writer, queue in list(self.listeners.items()):
+            try:
+                queue.put_nowait(packet)
+            except asyncio.QueueFull:
+                writer.transport.abort()
+                self.listeners.pop(writer, None)
 
     async def subscribe(self, writer, i, reader):
-        queue = asyncio.Queue(1)
+        queue = asyncio.Queue(64)
         self.listeners[writer] = queue
         writer.write(encode(message(i, True)))
         try:
REPAIR
