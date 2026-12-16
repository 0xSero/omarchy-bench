def chain(locale):
    while locale:
        yield locale
        locale = locale.rpartition("-")[0]
    yield "en"


def lookup(catalog, locale, key):
    for candidate in chain(locale):
        if catalog.get(candidate, {}).get(key):
            return candidate, catalog[candidate][key]
    raise KeyError(key)


def category(locale, n):
    lang = locale.split("-")[0]
    n = abs(n)
    if lang == "ja":
        return "other"
    if lang == "fr":
        return "one" if n in (0, 1) else "other"
    if lang == "pl":
        if n == 1:
            return "one"
        if 2 <= n % 10 <= 4 and not 12 <= n <= 14:
            return "few"
        return "many"
    return "one" if n == 1 else "other"
