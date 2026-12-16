#!/usr/bin/env python3
"""Stand in for the LAN receiver and record the real helper protocol."""
import json
import os
import sys
import time

assert sys.argv[1:] == ["control"]
rows = [sys.stdin.readline() for _ in range(3)]
assert all(row.endswith("\n") for row in rows)
with open(os.environ["SPOTIFY_CONTROL_LOG"], "a") as log:
    print(json.dumps([row.rstrip("\n") for row in rows]), file=log)
time.sleep(0.03)
