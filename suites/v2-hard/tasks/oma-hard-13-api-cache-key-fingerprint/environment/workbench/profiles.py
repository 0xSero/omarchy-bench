"""Resolve named tray profiles on each launch of the usage client."""

import os
import tomllib


def config(state):
    try:
        with (state / "config.toml").open("rb") as stream:
            return tomllib.load(stream).get("profiles", {})
    except FileNotFoundError:
        return {}


def inherited(name, profiles):
    result = {}
    visited = set()
    while name is not None:
        if not isinstance(name, str) or name in visited or name not in profiles:
            raise ValueError("unresolvable profile")
        visited.add(name)
        profile = profiles[name]
        for field in ("provider", "account", "credentialEnv"):
            if field in profile:
                result[field] = profile[field]
        name = profile.get("extends")
    return result


def expand(request, state):
    if "profile" not in request:
        return request
    resolved = inherited(request["profile"], config(state))
    key = os.environ.get(resolved["credentialEnv"])
    if not key:
        raise ValueError("missing profile credential")
    return {
        **request,
        "provider": resolved["provider"],
        "account": resolved["account"],
        "key": key,
    }
