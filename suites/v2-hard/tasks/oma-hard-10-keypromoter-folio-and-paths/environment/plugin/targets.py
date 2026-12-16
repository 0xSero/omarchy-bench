import posixpath
from urllib.parse import unquote, urlsplit

def folder(value, home):
    if value.startswith("file://"):
        uri = urlsplit(value)
        value = uri.path
    if value.startswith("~/"):
        value = home + value[1:]
    return posixpath.normpath(value)

def target(argv, home):
    if not isinstance(argv,list) or not argv or not all(isinstance(s,str) for s in argv):
        raise ValueError("invalid launcher argument vector")
    if len(argv)==2 and argv[0]=="folio":
        return ("folder",folder(argv[1],home))
    if len(argv)==2 and argv[0]=="gtk-launch":
        return ("desktop",argv[1])
    return ("argv",tuple(argv))
