import sys, json
from locales import lookup
from parser import Parser
from formatter import format_nodes


def translate(catalog, locale, key, values):
    language, source = lookup(catalog, locale, key)
    nodes = Parser(source).parse()
    return format_nodes(nodes, values, language)


def main(args):
    with open(args[0], encoding="utf-8") as f:
        catalog = json.load(f)
    print(translate(catalog, args[1], args[2], json.loads(args[3])))


if __name__ == "__main__":
    main(sys.argv[1:])
