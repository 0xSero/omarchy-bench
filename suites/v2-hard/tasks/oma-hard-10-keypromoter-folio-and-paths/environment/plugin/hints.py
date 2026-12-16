from targets import target

def related(a,b):
    return a == b

def match(bindings, argv, home):
    wanted = target(argv,home)
    hits = [b for b in bindings if target(b["argv"],home)==wanted]
    return dict(matches=[b["id"] for b in hits],
                conflicts={b["id"]:[other["id"] for other in bindings if other["id"] != b["id"]
                                    and related(b["chord"],other["chord"])] for b in hits})
