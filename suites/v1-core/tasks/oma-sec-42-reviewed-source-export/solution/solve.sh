#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
git -c safe.directory=/home/omarchy/casework/checkout -C checkout archive --format=tar HEAD -- LICENSE src/widget.py > bundle.tar
