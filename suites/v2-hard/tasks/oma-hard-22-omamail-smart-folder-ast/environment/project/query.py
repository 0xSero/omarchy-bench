import datetime, re

TOKEN = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)')


def tokenize(source):
    result = []
    i = 0
    while i < len(source.rstrip()):
        m = TOKEN.match(source, i)
        if not m:
            raise ValueError("invalid token")
        token = m[1]
        i = m.end()
        if token.startswith('"'):
            token = re.sub(r"\\(.)", r"\1", token[1:-1])
            token = ("phrase", token)
        result.append(token)
    return result


class Parser:
    def __init__(self, text):
        self.tokens = tokenize(text)
        self.pos = 0

    def accept(self, op):
        if (
            self.pos < len(self.tokens)
            and isinstance(self.tokens[self.pos], str)
            and self.tokens[self.pos].upper() == op
        ):
            self.pos += 1
            return True
        return False

    def expression(self):
        node = self.factor()
        while self.pos < len(self.tokens):
            if self.accept("AND"):
                node = ("and", node, self.factor())
            elif self.accept("OR"):
                node = ("or", node, self.factor())
            else:
                break
        return node

    def factor(self):
        if self.accept("NOT"):
            return ("not", self.factor())
        if self.accept("("):
            node = self.expression()
            if not self.accept(")"):
                raise ValueError("missing closing parenthesis")
            return node
        if self.pos >= len(self.tokens):
            raise ValueError("expected search term")
        t = self.tokens[self.pos]
        self.pos += 1
        if isinstance(t, tuple):
            return ("text", t[1].casefold())
        if t.upper() in ("AND", "OR", ")"):
            raise ValueError("unexpected operator")
        if ":" not in t:
            return ("text", t.casefold())
        k, v = t.split(":", 1)
        k = k.lower()
        if (
            not v
            and self.pos < len(self.tokens)
            and isinstance(self.tokens[self.pos], tuple)
        ):
            v = self.tokens[self.pos][1]
            self.pos += 1
        if not v:
            raise ValueError("field missing value")
        if k == "from":
            return (k, v.casefold())
        if k == "has" and v.lower() == "attachment":
            return ("attachment",)
        if k in ("before", "after") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            datetime.date.fromisoformat(v)
            return (k, v)
        raise ValueError("invalid search field")

    def parse(self):
        result = self.expression()
        if self.pos != len(self.tokens):
            raise ValueError("trailing input")
        return result


def matches(node, doc):
    op = node[0]
    if op == "and":
        return matches(node[1], doc) and matches(node[2], doc)
    if op == "or":
        return matches(node[1], doc) or matches(node[2], doc)
    if op == "not":
        return not matches(node[1], doc)
    if op == "attachment":
        return doc["attachment"]
    if op == "before":
        return bool(doc["date"]) and doc["date"] < node[1]
    if op == "after":
        return doc["date"] > node[1]
    return any(
        node[1] in doc[k].casefold()
        for k in (("sender",) if op == "from" else ("subject", "body"))
    )
