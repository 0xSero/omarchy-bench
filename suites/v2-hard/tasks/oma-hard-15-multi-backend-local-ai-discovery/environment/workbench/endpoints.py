import ipaddress
from urllib.parse import urlsplit


def eligible(url):
    if not isinstance(url, str) or any(c.isspace() or ord(c) < 32 for c in url):
        return False
    if any(c in url for c in ("#", "\\\\")):
        return False
    try:
        split = urlsplit(url)
        if split.scheme not in ("http", "https") or not split.hostname:
            return False
        if any(c in split.netloc for c in ("@", "%")):
            return False
        host = split.hostname
        port = split.port
        expected = "[" + host + "]" if ":" in host else host
        if port is not None:
            expected += ":" + str(port)
        if split.netloc.lower() != expected.lower():
            return False
        if host.lower() == "localhost":
            return True
        return bool(ipaddress.ip_address(host))
    except ValueError:
        return False
