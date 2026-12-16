import re

def rgb(color):
    if not isinstance(color,str) or not re.fullmatch(r"#[a-fA-F0-9]{6}",color):
        raise ValueError("invalid palette color")
    return [int(color[n:n+2],16)/255 for n in (1,3,5)]

def luminance(color):
    r,g,b = rgb(color)
    return .299*r+.587*g+.114*b

def ratio(a,b):
    low,high = sorted([luminance(a),luminance(b)])
    return (high+.05)/(low+.05)

def colors(tokens, selected):
    for key in ("surface","selection","text","inverseText"):
        rgb(tokens[key])
    fill = tokens["selection" if selected else "surface"].lower()
    ink = tokens["text"].lower()
    return fill, ink
