"""Wire format shared by the shell, status panel and diagnostic CLI."""
import json

class RequestError(ValueError):
    pass

def decode(line):
    try:
        request = json.loads(line)
    except (ValueError, UnicodeError) as exc:
        raise RequestError("malformed request") from exc
    if not isinstance(request, dict):
        raise RequestError("request must be an object")
    action = request.get("op")
    if not isinstance(action, str) or not action:
        raise RequestError("missing operation")
    return request

def encode(reply):
    return json.dumps(reply, ensure_ascii=False, allow_nan=False)

def serve(stream, output, dispatch):
    failed = False
    for line in stream:
        try:
            request = decode(line)
            result = dispatch(request)
            reply = {"ok": True, "result": result}
        except (ValueError, KeyError, TypeError, OSError) as exc:
            failed = True
            reply = {"ok": False, "error": str(exc)}
        print(encode(reply), file=output, flush=True)
    return int(failed)

def text(request, key):
    value = request[key]
    if not isinstance(value, str) or not value:
        raise RequestError(key + " must be a non-empty string")
    return value

def integer(request, key, minimum=0):
    value = request[key]
    if type(value) is not int or value < minimum:
        raise RequestError(key + " is outside its integer domain")
    return value
