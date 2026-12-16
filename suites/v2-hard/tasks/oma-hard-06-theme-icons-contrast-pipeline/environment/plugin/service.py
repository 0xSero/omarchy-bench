from protocol import text
from icons import resolve
from palette import colors

def handle(store, request):
    if request["op"] != "render":
        raise ValueError("unknown tile action")
    name = text(request,"theme")
    icon = text(request,"icon")
    selected = request["selected"]
    if type(selected) is not bool:
        raise ValueError("selected must be boolean")
    with store.lock():
        theme = store.read("themes.json", {})[name]
        fill, ink = colors(theme["palette"], selected)
        url = resolve(store, name, theme["icons"], icon)
        return dict(icon=url, background=fill, foreground=ink)
