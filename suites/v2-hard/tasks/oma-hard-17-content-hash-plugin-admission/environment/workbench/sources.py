import os
import stat
import tarfile
import zipfile


def local(root):
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            yield name, "directory", None
        elif stat.S_ISREG(mode):
            yield name, "file", path.read_bytes()
        else:
            raise ValueError("unsupported filesystem entry")


def zipped(path):
    with zipfile.ZipFile(path) as archive:
        for record in archive.infolist():
            name = record.filename
            mode = stat.S_IFMT(record.external_attr >> 16)
            if record.is_dir() and mode in (0, stat.S_IFDIR):
                yield name[:-1], "directory", None
            elif not record.is_dir() and mode in (0, stat.S_IFREG):
                yield name, "file", archive.read(record)
            else:
                yield name, "file", b""


def tarred(path):
    with tarfile.open(path) as archive:
        for record in archive:
            if record.isdir():
                yield record.name, "directory", None
            elif record.isfile():
                yield record.name, "file", archive.extractfile(record).read()
            else:
                raise ValueError("unsupported tar entry")


def read(path):
    if path.is_symlink():
        raise ValueError("unexpected link")
    if path.is_dir():
        return local(path)
    if zipfile.is_zipfile(path):
        return zipped(path)
    if tarfile.is_tarfile(path):
        return tarred(path)
    raise ValueError("unknown source format")
