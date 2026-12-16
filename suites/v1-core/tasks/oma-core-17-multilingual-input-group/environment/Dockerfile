FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/fcitx5
cat > .config/fcitx5/profile <<'END_FILE'
[Groups/0]
Name=Writing
Default Layout=us
DefaultIM=keyboard-us

[Groups/0/Items/0]
Name=keyboard-us
Layout=

[Groups/0/Items/1]
Name=keyboard-us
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
0=Control+space
1=Hangul
2=Zenkaku_Hankaku

[Hotkey/AltTriggerKeys]
0=Shift_L

[Behavior]
ActiveByDefault=True
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
