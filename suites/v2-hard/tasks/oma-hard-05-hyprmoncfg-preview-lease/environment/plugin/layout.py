def measure(available, rows):
    height = min(available, 44 + 32 * rows)
    footer = 44
    body = min(rows * 32, height)
    return dict(height=height, body=body, footer=footer)
