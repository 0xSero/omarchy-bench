import html, json


def message(i, result):
    return {"jsonrpc": "2.0", "id": i, "result": result}


def error(i, code, text):
    return {"jsonrpc": "2.0", "id": i, "error": {"code": code, "message": text}}


def encode(value):
    return (json.dumps(value, ensure_ascii=False) + "\n").encode()


def decode(raw):
    obj = json.loads(raw)
    if (
        not isinstance(obj, dict)
        or obj.get("jsonrpc") != "2.0"
        or not isinstance(obj.get("method"), str)
    ):
        raise ValueError("invalid request")
    params = obj.get("params", {})
    if not isinstance(params, dict):
        raise ValueError("invalid params")
    return obj.get("id"), obj["method"], params


def notification(app, body, urgency="normal"):
    if (
        not isinstance(app, str)
        or not isinstance(body, str)
        or urgency not in ("low", "normal", "critical")
    ):
        raise ValueError("invalid notification")
    return dict(
        app=app, body=body.replace("<", "&lt;").replace(">", "&gt;"), urgency=urgency
    )
