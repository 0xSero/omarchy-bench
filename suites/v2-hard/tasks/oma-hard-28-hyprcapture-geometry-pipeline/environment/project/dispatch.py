import subprocess


def dispatch(dest, data, fmt, clipboard, notification):
    mime = {"png": "image/png", "ppm": "image/x-portable-pixmap"}[fmt]
    copy = {
        "wayland": ["wl-copy", "--type", mime],
        "x11": ["xclip", "-selection", "clipboard", "-t", mime, "-i"],
        "none": [],
    }[clipboard]
    notify = {
        "internal": ["notify-send", "Capture", str(dest)],
        "system": ["notify-send", "Capture", str(dest)],
        "none": [],
    }[notification]
    if copy:
        subprocess.run(copy, input=data, check=True)
    if notify:
        subprocess.run(notify, check=True)
