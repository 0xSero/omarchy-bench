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
cat > 'retry.py' <<'ORACLE_MODULE'
def progress(count=0, deadline=None, status="ready"):
    return {"attempts": count, "next": deadline, "status": status}


def due(previous, now):
    if previous["status"] == "paused":
        return False
    if previous["next"] is None:
        return True
    return now >= previous["next"]


def deferred(previous, response, now, seed):
    count = previous["attempts"] + 1
    if count >= 4:
        return progress(count, None, "paused")
    exponential = 2**count
    jitter = (seed + count) % 3
    minimum = max(0, response.get("retryAfter", 0))
    delay = min(60, max(minimum, exponential + jitter))
    return progress(count, now + delay, "waiting")
ORACLE_MODULE
cat > 'session.py' <<'ORACLE_MODULE'
from retry import progress, deferred
from wire import string


def login(request):
    return {"token": string(request, "token"), "retry": progress()}


def consume(session, response, now, seed):
    status = response["status"]
    if status == 401:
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
ORACLE_MODULE
cat > 'transport.py' <<'ORACLE_MODULE'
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
        return max(0, int(deadline.timestamp()) - now)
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
ORACLE_MODULE
