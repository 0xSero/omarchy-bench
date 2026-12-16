import select
import socket
import subprocess
import sys
from contextlib import contextmanager

HELPER = "/home/omarchy/omarchy-spotify/scripts/oauth-listener.py"


@contextmanager
def exchange():
    with socket.socket() as chosen:
        chosen.bind(("127.0.0.1", 0))
        port = chosen.getsockname()[1]
    proc = subprocess.Popen([sys.executable, HELPER, str(port)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        assert select.select([proc.stdout], [], [], 3)[0]
        assert proc.stdout.readline() == b"READY\n"
        with socket.create_connection(("127.0.0.1", port), timeout=2) as client:
            yield proc, client
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=2)


def request(proc, client):
    client.sendall(b"GET /callback?code=example&state=t HTTP/1.1\r\n\r\n")
    assert select.select([proc.stdout], [], [], 2)[0]
    assert proc.stdout.readline() == b"GET /callback?code=example&state=t HTTP/1.1\n"


def test_split_response():
    with exchange() as (proc, client):
        request(proc, client)
        header = b"HTTP/1.1 200 OK\r\nContent-Length: 8\r\n\r\n"
        proc.stdin.write(header + b"ab")
        proc.stdin.flush()
        assert not select.select([client], [], [], .08)[0]
        proc.stdin.write(b"cdefgh")
        proc.stdin.flush()
        assert client.makefile("rb").read() == header + b"abcdefgh"
        assert proc.wait(timeout=2) == 0


def test_browser_disconnect():
    with exchange() as (proc, client):
        client.sendall(b"GET /call")
        client.shutdown(socket.SHUT_WR)
        assert proc.wait(timeout=2) == 23


def test_qml_disconnect():
    with exchange() as (proc, client):
        request(proc, client)
        proc.stdin.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\na")
        proc.stdin.close()
        assert proc.wait(timeout=2) == 23
        assert client.recv(64) == b""
