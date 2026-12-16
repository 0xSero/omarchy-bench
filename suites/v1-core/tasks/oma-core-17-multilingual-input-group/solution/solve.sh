#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/fcitx5
cat > .config/fcitx5/profile <<'END_FILE'
[Groups/0]
Name=Writing
Default Layout=us
DefaultIM=pinyin

[Groups/0/Items/0]
Name=keyboard-us
Layout=

[Groups/0/Items/1]
Name=pinyin
Layout=

[Groups/0/Items/2]
Name=hangul
Layout=us

[GroupOrder]
0=Writing
END_FILE
mkdir -p .config/fcitx5
cat > .config/fcitx5/config <<'END_FILE'
[Hotkey/TriggerKeys]
0=Hangul
1=Zenkaku_Hankaku

[Hotkey/AltTriggerKeys]
0=Shift_L

[Behavior]
ActiveByDefault=False
END_FILE
