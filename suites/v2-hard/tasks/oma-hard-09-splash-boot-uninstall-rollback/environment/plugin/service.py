from contextlib import nullcontext
from artifacts import PATHS, LEGACY, capture, owned, render, restore
from protocol import text
from journal import begin, clear, recover, boundary

def handle(store, request):
    op = request["op"]
    if op not in ("apply","uninstall","status"):
        raise ValueError("unknown lock theme action")
    with nullcontext():
        recover(store)
        previous = store.read("install.json", None)
        if op == "status":
            return previous["theme"] if previous else None
        theme = text(request,"theme") if op == "apply" else None
        begin(store, [*PATHS,LEGACY,"install.json"])
        originals = capture(store, PATHS)
        for index,name in enumerate(PATHS,1):
            if op == "apply":
                store.write_bytes(name, render(theme))
            elif previous and index <= 2:
                restore(store,name, previous["originals"][name])
            boundary(request,index)
        if op == "apply":
            store.write("install.json",dict(theme=theme,originals=originals))
        else:
            (store.path/"install.json").unlink(missing_ok=True)
        clear(store)
        return theme if theme is not None else True
