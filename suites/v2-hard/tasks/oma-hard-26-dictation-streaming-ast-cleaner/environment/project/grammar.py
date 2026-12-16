CONTROLS = [
    (("question", "mark"), "question"),
    (("new", "paragraph"), "paragraph"),
    (("no", "wait"), "reset"),
    (("scratch", "that"), "undo"),
    (("period",), "period"),
]


def has(words, pos, phrase):
    return [w.text.casefold() for w in words[pos : pos + len(phrase)]] == list(phrase)


def locate(words, pos, phrase):
    for i in range(pos, len(words)):
        if has(words, i, phrase):
            return i
    return len(words)


def scan(words):
    i = 0
    while i < len(words):
        if has(words, i, ("code", "mode")):
            start = i + 2
            end = locate(words, start, ("end",))
            if end < len(words):
                yield "literal", words[start:end]
                i = end + 2
                continue
        if has(words, i, ("actually", "replace")):
            start = i + 2
            mid = locate(words, start, ("with",))
            end = locate(words, mid + 1, ("end", "replace"))
            if start < mid < end - 1 and end < len(words):
                yield "replace", (words[start:mid], words[mid + 1 : end])
                i = end + 2
                continue
            yield "literal_speech", words[i:]
            return
        for phrase, kind in CONTROLS:
            if has(words, i, phrase):
                yield kind, None
                i += len(phrase)
                break
        else:
            yield "word", words[i]
            i += 1
