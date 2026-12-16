import re
from syntax import Text, Slot, Pound, Choice


class Parser:
    def __init__(self, source):
        self.s = source
        self.i = 0

    def peek(self):
        return self.s[self.i : self.i + 1]

    def eat(self, t):
        if not self.s.startswith(t, self.i):
            return False
        self.i += len(t)
        return True

    def spaces(self):
        while self.peek().isspace():
            self.i += 1

    def token(self, pattern):
        self.spaces()
        m = re.compile(pattern).match(self.s, self.i)
        if not m:
            raise ValueError(f"expected token near {self.i}")
        self.i = m.end()
        self.spaces()
        return m[0]

    def must(self, t):
        if not self.eat(t):
            raise ValueError(f"expected {t} near {self.i}")

    def quoted(self):
        self.i += 1
        out = ""
        while self.i < len(self.s):
            if self.eat("''"):
                out += "'"
                continue
            if self.eat("'"):
                return out
            out += self.peek()
            self.i += 1
        return out

    def message(self):
        result = []
        literal = ""

        def flush():
            nonlocal literal
            if literal:
                result.append(Text(literal))
                literal = ""

        while self.i < len(self.s) and self.peek() != "}":
            if self.eat("`"):
                end = self.s.find("`", self.i)
                if end < 0:
                    raise ValueError("unterminated code span")
                literal += "`" + self.s[self.i : end + 1]
                self.i = end + 1
            elif self.eat("''"):
                literal += "'"
            elif self.peek() == "'" and self.s[self.i + 1 : self.i + 2] in (
                "{",
                "}",
                "#",
            ):
                literal += self.quoted()
            elif self.eat("{"):
                flush()
                result.append(self.argument())
            elif self.eat("#"):
                flush()
                result.append(Pound())
            else:
                literal += self.peek()
                self.i += 1
        flush()
        return result

    def argument(self):
        name = self.token(r"[A-Za-z_][\w.-]*")
        if self.eat("}"):
            return Slot(name)
        self.must(",")
        kind = self.token(r"\w+")
        if kind not in ("plural", "select"):
            raise ValueError("unknown argument type")
        self.must(",")
        self.spaces()
        offset = 0
        if kind == "plural" and self.eat("offset:"):
            offset = int(self.token(r"\d+"))
        cases = {}
        while not self.eat("}"):
            key = self.token(r"=\d+|[\w.-]+")
            if kind == "plural" and not (
                key.startswith("=")
                or key in ("zero", "one", "two", "few", "many", "other")
            ):
                raise ValueError("plural category")
            if key.startswith("=") and kind == "plural":
                key = "=" + str(int(key[1:]))
            if key in cases:
                raise ValueError("duplicate selector")
            self.must("{")
            end = self.s.find("}", self.i)
            if end < 0:
                raise ValueError("unfinished selector")
            cases[key] = Parser(self.s[self.i : end]).parse()
            self.i = end + 1
            self.spaces()
        if "other" not in cases:
            raise ValueError("missing other branch")
        return Choice(name, kind, offset, cases)

    def parse(self):
        ast = self.message()
        if self.i != len(self.s):
            raise ValueError("unexpected closing brace")
        return ast
