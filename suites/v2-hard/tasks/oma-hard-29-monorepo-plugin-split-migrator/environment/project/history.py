from tree import project_tree


def headers(raw):
    head, message = raw.split(b"\n\n", 1)
    parents = []
    keep = []
    for line in head.splitlines():
        if line.startswith(b"parent "):
            parents.append(line[7:].decode())
        elif not line.startswith(b"tree "):
            keep.append(line)
    return parents, keep, message


def split(src, dst, tip, prefix):
    projected = {}
    trees = {}
    blobs = {}
    for rev in src.oid("rev-list", "--topo-order", "--reverse", tip).splitlines():
        parents, metadata, message = headers(src.read("commit", rev))
        parents = list(
            dict.fromkeys(projected[p] for p in parents if projected[p] is not None)
        )[:1]
        tree, present = project_tree(src, dst, rev, prefix, blobs)
        if not parents and not present:
            head = None
        elif len(parents) == 1 and trees[parents[0]] == tree and present is False:
            head = parents[0]
        else:
            lines = (
                [b"tree " + tree.encode()]
                + [b"parent " + p.encode() for p in parents]
                + metadata
            )
            head = dst.write("commit", b"\n".join(lines) + b"\n\n" + message)
            trees[head] = tree
        projected[rev] = head
    head = projected[tip]
    if head is None:
        raise ValueError("empty plugin history")
    dst.call("update-ref", "refs/heads/main", head)
    dst.call("reset", "--hard", head)
    return dict(source=tip, commit=head, tree=trees[head])
