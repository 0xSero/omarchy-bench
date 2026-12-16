#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/workbench
cat > 'store.py' <<'ORACLE_MODULE'
"""A small durable JSON store for desktop daemons with multiple callers."""

import fcntl
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_bytes(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor, temporary = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        sync_directory(path.parent)
    finally:
        Path(temporary).unlink(missing_ok=True)


class Document:
    def __init__(self, path):
        self.path = Path(path)
        self.guard = self.path.with_suffix(".lock")

    @contextmanager
    def lock(self):
        descriptor = os.open(self.guard, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield
        finally:
            os.close(descriptor)

    def read(self, default):
        try:
            raw = self.path.read_bytes()
        except FileNotFoundError:
            return default
        value = json.loads(raw)
        if not isinstance(value, type(default)):
            raise ValueError("unexpected document type")
        return value

    def write(self, value):
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False)
        atomic_bytes(self.path, (raw + "\n").encode())
ORACLE_MODULE
cat > 'settings.py' <<'ORACLE_MODULE'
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
        config.get("display", {}).get("currency"),
        os.environ.get("USAGE_CURRENCY"),
        "USD",
    )
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
ORACLE_MODULE
cat > 'account.py' <<'ORACLE_MODULE'
import hashlib
import json
from wire import string


def identity(request):
    provider = string(request, "provider")
    account = string(request, "account")
    key = string(request, "key")
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return json.dumps([provider, account, digest], separators=(",", ":"))


def window(request):
    now = request["now"]
    ttl = request["ttl"]
    if type(now) is not int or type(ttl) is not int or ttl < 0:
        raise ValueError("invalid clock")
    return now, ttl


def fresh(entry, now, ttl):
    return entry is not None and entry["at"] <= now < entry["at"] + ttl
ORACLE_MODULE
cat > 'service.py' <<'ORACLE_MODULE'
from profiles import expand
from account import identity, window, fresh
from settings import currency
from store import Document


def handle(request, state):
    request = expand(request, state)
    index = identity(request)
    now, ttl = window(request)
    unit = currency(state, request)
    cache = Document(state / "cache.json")
    with cache.lock():
        rows = cache.read({})
        entry = rows.get(index)
        hit = fresh(entry, now, ttl)
        if not hit:
            value = request.get("reading")
            if type(value) is not int:
                raise ValueError("refresh unavailable")
            entry = {"value": value, "at": now}
            rows[index] = entry
            cache.write(rows)
    return {"reading": entry["value"], "hit": hit, "currency": unit}
ORACLE_MODULE
cat > 'profiles.py' <<'ORACLE_MODULE'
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
                result.setdefault(field, profile[field])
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
ORACLE_MODULE
