"""Loopback development backend for previewing chat completions in the panel."""

import argparse, json, time, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def completion(model, text):
    return dict(
        id="preview",
        model=model,
        object="chat.completion",
        choices=[
            dict(
                index=0,
                finish_reason="stop",
                message=dict(role="assistant", content=text),
            )
        ],
    )


def deltas(model, tokens):
    for token in tokens:
        yield dict(
            id="preview",
            model=model,
            object="chat.completion.chunk",
            choices=[dict(index=0, delta={"content": token}, finish_reason=None)],
        )
    yield dict(
        id="preview",
        model=model,
        object="chat.completion.chunk",
        choices=[dict(index=0, delta={}, finish_reason="stop")],
    )


def packet(value):
    return ("data: " + json.dumps(value, ensure_ascii=False) + "\n\n").encode()


class Backend(BaseHTTPRequestHandler):
    def json(self, status, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/v1/models":
            return self.json(404, {"error": "path"})
        self.json(
            200,
            dict(object="list", data=[{"id": self.server.model, "object": "model"}]),
        )

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            return self.json(404, {"error": "path"})
        try:
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            model = request["model"]
            if model != self.server.model:
                return self.json(404, {"error": "model"})
            messages = request["messages"]
            text = next(
                (m["content"] for m in reversed(messages) if m["role"] == "user"), ""
            )
        except (ValueError, TypeError, KeyError):
            return self.json(400, {"error": "invalid request"})
        if not request.get("stream"):
            return self.json(200, completion(model, text))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        try:
            for delta in deltas(model, text.splitlines(keepends=True) or [""]):
                self.wfile.write(packet(delta))
                self.wfile.flush()
                if self.server.delay:
                    time.sleep(self.server.delay)
            self.wfile.write(b"data: [DONE]\n\n")
        except ConnectionError:
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--model", default="preview")
    parser.add_argument("--delay", type=float, default=0)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Backend) as server:
        server.model = args.model
        server.delay = args.delay
        print(server.server_port, flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
