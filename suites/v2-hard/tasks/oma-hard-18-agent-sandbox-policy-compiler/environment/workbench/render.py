def firewall(name, rules):
    lines = [
        "table inet plugin_" + name + " {",
        "  chain output {",
        "    type filter hook output priority 0; policy drop;",
    ]
    for family, network, port in rules:
        lines.append(f"    {family} daddr {network} tcp dport {port} accept")
    return "\n".join(lines + ["  }", "}", ""])


def service_unit():
    return "\n".join(
        [
            "[Service]",
            "NoNewPrivileges=yes",
            "ProtectSystem=strict",
            "ProtectHome=no",
            "PrivateTmp=yes",
            "",
        ]
    )


def command(image, bindings):
    argv = [
        "podman",
        "run",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
    ]
    for target, source in bindings:
        argv.extend(["--volume", source + ":" + target + ":ro"])
    return argv + [image]
