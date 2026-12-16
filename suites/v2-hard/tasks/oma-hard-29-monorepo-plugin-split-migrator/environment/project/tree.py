import json


def rewrite(data, prefix):
    manifest = json.loads(data)
    updated = {}
    for k, path in manifest["entryPoints"].items():
        updated[k] = path.removeprefix(prefix + "/")
    if updated == manifest["entryPoints"]:
        return data
    manifest["entryPoints"] = updated
    return (
        json.dumps(
            manifest, sort_keys=True, ensure_ascii=False, separators=(", ", ": ")
        )
        + "\n"
    ).encode()


def project_tree(src, dst, rev, prefix, blobs):
    dst.call("read-tree", "--empty")
    index = []
    for mode, kind, oid, name in src.entries(rev, prefix):
        if kind != "blob":
            raise ValueError("unsupported file kind")
        key = (oid, name == "manifest.json")
        if key not in blobs:
            data = src.read("blob", oid)
            if name == "manifest.json":
                data = rewrite(data, prefix)
            blobs[key] = dst.write("blob", data)
        index.append(f"{mode} {blobs[key]}\t{name}\0".encode())
    if index:
        dst.call("update-index", "-z", "--index-info", data=b"".join(index))
    return dst.oid("write-tree"), bool(index)
