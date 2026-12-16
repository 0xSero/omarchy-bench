from dataclasses import replace
from grammar import scan
from words import align


class Transcript:
    def __init__(self):
        self.current = []
        self.sentences = []

    def commit(self, mark=".", paragraph=False):
        if self.current:
            self.sentences.append((self.current, mark, paragraph))
            self.current = []

    def change(self, old, new):
        key = [w.text.casefold() for w in old]
        for i in range(len(self.current) - len(old) + 1):
            span = self.current[i : i + len(old)]
            if (
                not any(w.literal for w in span)
                and [w.text.casefold() for w in span] == key
            ):
                self.current[i : i + len(old)] = align(span, new)
                return

    def apply(self, words):
        for kind, value in scan(words):
            if kind == "word":
                self.current.append(value)
            elif kind == "literal":
                self.current.extend(replace(w, literal=True) for w in value)
            elif kind == "literal_speech":
                self.current.extend(value)
            elif kind == "replace":
                self.change(*value)
            elif kind == "reset":
                self.current = []
            elif kind == "undo":
                if self.current:
                    self.current = []
                else:
                    # Remove the punctuation boundary and reopen the sentence for editing.
                    self.current = self.sentences.pop()[0] if self.sentences else []
            else:
                self.commit("?" if kind == "question" else ".", kind == "paragraph")
        self.commit()
        return self.sentences
