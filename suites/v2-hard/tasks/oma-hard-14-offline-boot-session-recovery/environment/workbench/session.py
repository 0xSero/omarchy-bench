from retry import progress, deferred
from wire import string


def login(request):
    return {"token": string(request, "token"), "retry": progress()}


def consume(session, response, now, seed):
    status = response["status"]
    if status in (401, "offline", "timeout"):
        return None
    if status == 200:
        token = string(response, "token") if "token" in response else session["token"]
        return {"token": token, "retry": progress()}
    if status not in ("offline", "timeout", 429, 500, 503):
        raise ValueError("invalid transport status")
    return {
        "token": session["token"],
        "retry": deferred(session["retry"], response, now, seed),
    }
