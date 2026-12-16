#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/toast <<'END_FILE'
#!/usr/bin/python3
from html import escape
from pathlib import Path
import os, sys
if len(sys.argv) != 3:
    sys.exit(64)
title, message = (escape(s, quote=False) for s in sys.argv[1:])
bus = Path(__file__).resolve().parents[1] / "libexec/desktop-bus"
os.execv(bus, [str(bus), "notify", "--", f"<b>{title}</b>\n{message}"])
END_FILE
chmod 755 bin/toast
