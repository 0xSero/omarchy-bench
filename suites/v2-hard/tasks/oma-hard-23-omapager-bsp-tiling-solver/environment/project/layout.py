def tile(bounds, items, outer, inner):
    if not items:
        return {}
    bounds = bounds.inset(outer)

    def divide(box, group):
        if len(group) == 1:
            return {group[0].id: box}
        a, b = box.split(inner)
        midpoint = (len(group) + 1) // 2
        return divide(a, group[:midpoint]) | divide(b, group[midpoint:])

    return divide(bounds, items)


def workspace(bounds, items, outer, inner):
    tiled = [w for w in items if w.mode == "tile"]
    result = tile(bounds, tiled, outer, inner)
    for w in items:
        if w.mode == "fullscreen":
            result[w.id] = bounds
        elif w.rect is not None:
            result[w.id] = bounds.place(w.rect)
    return {i: r.as_list() for i, r in result.items()}
