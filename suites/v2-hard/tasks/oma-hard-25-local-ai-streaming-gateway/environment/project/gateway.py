import json, sys, http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from config import Settings
from quota import Quotas
from upstream import Unavailable, chunks, open_reply
from frames import events


class Handler(BaseHTTPRequestHandler):
    def reject(self, code, reason):
        body = json.dumps({"error": reason}).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            return self.reject(404, "route")
        cfg = self.server.cfg
        client = cfg.authenticate(self.headers.get("Authorization", ""))
        if client is None:
            return self.reject(401, "credentials")
        try:
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            model = payload["model"]
        except (ValueError, TypeError, KeyError):
            return self.reject(400, "request")
        if not isinstance(model, str) or model not in cfg.models:
            return self.reject(404, "model")
        if not self.server.quotas.admit(client):
            return self.reject(429, "quota")
        route = cfg.models[model]
        payload["model"] = model
        try:
            conn, reply, first = open_reply(
                route, json.dumps(payload).encode(), cfg.timeout
            )
        except Unavailable:
            return self.reject(502, "upstreams unavailable")
        try:
            ctype = reply.getheader("Content-Type", "application/octet-stream")
            self.send_response(reply.status)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            parts = chunks(reply, first)
            if ctype.split(";")[0] == "text/event-stream":
                parts = events(parts)
            for part in parts:
                self.wfile.write(part)
                self.wfile.flush()
        except (TimeoutError, ConnectionError, http.client.HTTPException):
            pass
        finally:
            conn.close()


def main(path):
    with open(path) as f:
        cfg = Settings(json.load(f))
    with ThreadingHTTPServer(("127.0.0.1", cfg.port), Handler) as server:
        server.cfg = cfg
        server.quotas = Quotas(cfg.capacity, cfg.rate)
        print(server.server_port, flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main(sys.argv[1])
