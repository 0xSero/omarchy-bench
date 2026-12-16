import re


COMPONENT = r"[a-z0-9]+(?:[._-][a-z0-9]+)*"
IMAGE = re.compile(rf"{COMPONENT}(?:/{COMPONENT})*@sha256:[a-f0-9]{{64}}")


def identity(manifest):
    if set(manifest) != {"id", "image", "mounts", "egress"}:
        raise ValueError("unexpected policy fields")
    name = manifest["id"]
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", name):
        raise ValueError("invalid id")
    image = manifest["image"]
    if not (IMAGE.fullmatch(image) or image.endswith(":latest")):
        raise ValueError("invalid image")
    return name, image
