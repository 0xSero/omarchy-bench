def events(chunks):
    import io

    buf = b""
    for piece in chunks:
        buf += piece
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            if line.startswith(b"data:"):
                yield b"data: " + line[5:].strip() + b"\n\n"
