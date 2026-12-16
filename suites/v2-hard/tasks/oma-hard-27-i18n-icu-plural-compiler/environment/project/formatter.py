from syntax import Text, Slot, Pound
from locales import category


def format_nodes(nodes, args, locale, count=None):
    out = []
    for node in nodes:
        if isinstance(node, Text):
            out.append(node.value)
            continue
        if isinstance(node, Pound):
            out.append("#" if count is None else str(count))
            continue
        value = args[node.name]
        if isinstance(node, Slot):
            out.append(str(value))
            continue
        if node.kind == "select":
            selector = str(value)
            inner = count
        else:
            if type(value) is not int or value < 0:
                raise ValueError("plural needs nonnegative integer")
            inner = value - node.offset
            exact = f"={inner}"
            selector = exact if exact in node.cases else category(locale, inner)
        branch = node.cases.get(selector, node.cases["other"])
        rendered = format_nodes(branch, args, locale)
        out.append(
            rendered.replace("#", str(inner)) if node.kind == "plural" else rendered
        )
    return "".join(out)
