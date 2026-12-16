import os
import tomllib


def currency(state, request):
    path = state / "config.toml"
    try:
        with path.open("rb") as stream:
            config = tomllib.load(stream)
    except FileNotFoundError:
        config = {}
    values = (
        request.get("currency"),
        os.environ.get("USAGE_CURRENCY"),
        config.get("display", {}).get("currency"),
        "USD",
    )
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
