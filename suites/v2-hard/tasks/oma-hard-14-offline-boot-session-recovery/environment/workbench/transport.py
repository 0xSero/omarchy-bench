"""Adapt offline captures from the desktop HTTP client to session events."""

from email.utils import parsedate_to_datetime


def retry_after(value, now):
    if not isinstance(value, str):
        return 0
    value = value.strip()
    if value.isascii() and value.isdecimal():
        return int(value)
    try:
        deadline = parsedate_to_datetime(value)
        if deadline.tzinfo is None:
            return 0
        return max(0, int(deadline.timestamp()))
    except (ValueError, TypeError, OverflowError):
        return 0


def expand(request, state):
    if request.get("op") != "tick" or "exchange" not in request:
        return request
    exchange = request["exchange"]
    status = exchange.get("status")
    if status is None:
        status = "timeout" if exchange.get("error") == "deadline" else "offline"
    response = {"status": status}
    if status == 429:
        headers = exchange.get("headers", {})
        for name, value in headers.items():
            if name.lower() == "retry-after":
                response["retryAfter"] = retry_after(value, request["now"])
                break
    if status == 200 and "refresh_token" in exchange.get("body", {}):
        response["token"] = exchange["body"]["refresh_token"]
    return {**request, "response": response}
