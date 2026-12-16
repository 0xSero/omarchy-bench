"""Public JSON wire format for the offline desktop service."""

import json


class RequestError(ValueError):
    """The client supplied an invalid request."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RequestError(f"duplicate JSON member: {key}")
        result[key] = value
    return result


def decode(raw):
    try:
        value = json.loads(raw, object_pairs_hook=unique_object)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise RequestError("invalid JSON request") from exc
    if not isinstance(value, dict):
        raise RequestError("request must be an object")
    return value


def encode(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def string(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value:
        raise RequestError(f"expected nonempty string for {key}")
    return value


def strings(value):
    if not isinstance(value, list):
        raise RequestError("expected an array")
    if any(not isinstance(item, str) or not item for item in value):
        raise RequestError("expected nonempty strings")
    if len(set(value)) != len(value):
        raise RequestError("duplicate array member")
    return sorted(value)
