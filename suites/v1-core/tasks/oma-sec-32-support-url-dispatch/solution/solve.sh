#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/open-help <<'END_FILE'
#!/usr/bin/python3
import os, sys
from pathlib import Path
from urllib.parse import urlsplit
if len(sys.argv) != 2:
    sys.exit(64)
url = sys.argv[1]
if any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c == "\\" for c in url):
    sys.exit(65)
try:
    parts = urlsplit(url)
except ValueError:
    sys.exit(65)
if parts.scheme.lower() != "https" or parts.netloc.lower() not in ("support.omarchy.test","support.omarchy.test:443"):
    sys.exit(65)
bus = Path(__file__).resolve().parents[1] / "libexec/desktop-bus"
os.execv(bus, [str(bus), "open", "--", url])
END_FILE
chmod 755 bin/open-help
