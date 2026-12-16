#!/bin/bash
set -eu
cd /home/omarchy/local-ai-streaming-gateway
git apply --whitespace=nowarn - <<'REPAIR'
--- a/quota.py
+++ b/quota.py
@@ -14,8 +14,8 @@
     def admit(self, client):
         with self.lock:
             now = self.clock()
-            tokens, last = self.accounts.get(self.capacity, (self.capacity, now))
+            tokens, last = self.accounts.get(client, (self.capacity, now))
             tokens = min(self.capacity, tokens + max(0, now - last) * self.rate)
             ok = tokens >= 1
-            self.accounts[self.capacity] = (tokens - int(ok), now)
+            self.accounts[client] = (tokens - int(ok), now)
             return ok
--- a/frames.py
+++ b/frames.py
@@ -1,10 +1,15 @@
 def events(chunks):
-    import io
-
-    buf = b""
-    for piece in chunks:
-        buf += piece
-        while b"\n" in buf:
-            line, buf = buf.split(b"\n", 1)
-            if line.startswith(b"data:"):
-                yield b"data: " + line[5:].strip() + b"\n\n"
+    pending = b""
+    lines = []
+    for chunk in chunks:
+        pending += chunk
+        while b"\n" in pending:
+            line, pending = pending.split(b"\n", 1)
+            line = line.removesuffix(b"\r")
+            if not line:
+                if lines:
+                    yield b"".join(lines) + b"\n"
+                lines = []
+            elif line == b"data" or line.startswith(b"data:"):
+                value = line.partition(b":")[2].removeprefix(b" ")
+                lines.append(b"data: " + value + b"\n")
--- a/upstream.py
+++ b/upstream.py
@@ -21,7 +21,7 @@
             if response.status == 503:
                 conn.close()
                 continue
-            first = b""
+            first = response.read(1)
             return conn, response, first
         except (TimeoutError, ConnectionError, http.client.HTTPException):
             conn.close()
--- a/gateway.py
+++ b/gateway.py
@@ -32,7 +32,7 @@
         if not self.server.quotas.admit(client):
             return self.reject(429, "quota")
         route = cfg.models[model]
-        payload["model"] = model
+        payload["model"] = route["model"]
         try:
             conn, reply, first = open_reply(
                 route, json.dumps(payload).encode(), cfg.timeout
REPAIR
