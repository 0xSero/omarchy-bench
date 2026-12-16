import http.client, socket
from urllib.parse import urlsplit


class Unavailable(Exception):
    pass


def open_reply(route, body, timeout):
    for base in route["upstreams"]:
        url = urlsplit(base)
        conn = http.client.HTTPConnection(url.hostname, url.port, timeout=timeout)
        try:
            conn.request(
                "POST",
                url.path.rstrip("/") + "/v1/chat/completions",
                body,
                {"Content-Type": "application/json"},
            )
            response = conn.getresponse()
            if response.status == 503:
                conn.close()
                continue
            first = b""
            return conn, response, first
        except (TimeoutError, ConnectionError, http.client.HTTPException):
            conn.close()
            continue
    raise Unavailable()


def chunks(response, first):
    if first:
        yield first
    while part := response.read1(8192):
        yield part
