def allocated(rows):
    return sum(row["fds"] for row in rows)

def spawn(rows, ids, generation):
    retained = [row for row in rows if row.get("role") != "wrapper"]
    for index,name in enumerate(ids):
        group = f"shell-{generation}-{index}"
        for role, fds in [("wrapper",1),("reader",2)]:
            retained.append(dict(owner="shell",role=role,fds=fds,group=group,plugin=name))
    return retained

def provision(store, ids, generation):
    current = store.read("processes.json", [])
    future = spawn(current, ids, generation)
    store.write("processes.json", future)
    if allocated(future) > store.read("capacity.json", 256):
        raise ValueError("no watch descriptors available")
