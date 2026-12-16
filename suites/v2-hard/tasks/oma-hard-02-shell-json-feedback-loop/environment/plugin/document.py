import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def normalize(doc):
    if not isinstance(doc, dict):
        raise ValueError("expected shell object")
    widgets = doc["widgets"]
    if not isinstance(widgets,list) or not all(isinstance(s,str) for s in widgets):
        raise ValueError("invalid widget list")
    try:
        value = Decimal(str(doc["scale"]))
    except InvalidOperation as exc:
        raise ValueError("invalid scale") from exc
    if not value.is_finite() or not Decimal("0.50") <= value <= Decimal("4"):
        raise ValueError("scale outside available modes")
    step = Decimal(".05")
    scale = float(round(value, 1))
    return dict(doc, scale=scale, widgets=sorted(set(widgets)))

def export(doc):
    return (json.dumps(doc, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False) + chr(10)).encode()
