from pathlib import Path

def read(path):
    try:
        return path.read_text().strip().lower()
    except OSError:
        return ""

def enumerate_cards(root):
    bus = root/"sys/bus/pci/devices"
    if not bus.exists():
        return
    for node in sorted(bus.iterdir()):
        vendor = read(node/"vendor")
        kind = read(node/"class")
        if vendor == "0x10de":
            yield node, read(node/"power/runtime_status")
