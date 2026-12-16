def render(sentences):
    chunks = []
    tokens = []
    separator = ""
    for words, mark, paragraph in sentences:
        row = []
        for i, w in enumerate(words):
            t = w.text
            if i == 0 and not w.literal and not t.startswith(("-", "/", "./")):
                t = t[:1].upper() + t[1:]
            if i == len(words) - 1:
                t += mark
            row.append(t)
            tokens.append(w.display(t))
        chunks.append(separator + " ".join(row))
        separator = "\n\n" if paragraph else " "
    return dict(text="".join(chunks), words=tokens)
