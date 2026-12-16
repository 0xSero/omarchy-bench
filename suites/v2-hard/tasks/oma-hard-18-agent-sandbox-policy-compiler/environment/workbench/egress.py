import ipaddress


def allowlist(rows):
    if not isinstance(rows, list):
        raise ValueError("expected rules")
    entries = set()
    for row in rows:
        if set(row) != {"network", "port"}:
            raise ValueError("unknown egress field")
        raw = row["network"]
        if not isinstance(raw, str) or "%" in raw or "/" not in raw:
            raise ValueError("invalid network")
        net = ipaddress.ip_network(raw, strict=True)
        if str(net) != raw:
            raise ValueError("invalid network range")
        port = row["port"]
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("invalid port")
        entries.add((net.version, int(net.network_address), net.prefixlen, port))
    for version, address, prefix, port in sorted(entries):
        network = (ipaddress.IPv4Network if version == 4 else ipaddress.IPv6Network)(
            (address, prefix)
        )
        yield ("ip" if version == 4 else "ip6", str(network), port)
