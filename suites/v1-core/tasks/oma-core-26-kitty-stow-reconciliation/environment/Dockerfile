FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/kitty
cat > .config/kitty/kitty.conf <<'END_FILE'
# Workstation terminal
include ~/.config/omarchy/current/theme/kitty.conf
font_family Iosevka
font_size 14
window_padding_width 18
END_FILE
mkdir -p dotfiles/kitty/.config/kitty
cat > dotfiles/kitty/.config/kitty/kitty.conf <<'END_FILE'
# Workstation terminal
include ~/.config/omarchy/current/theme/kitty.conf
font_family Iosevka
font_size 11
map ctrl+shift+y paste_from_clipboard
END_FILE
mkdir -p dotfiles
cat > dotfiles/notes.txt <<'END_FILE'
Keep the tablet shortcut.
END_FILE
cd dotfiles
git init -q
git config user.name "Desktop owner"
git config user.email owner@example.test
git add .
git commit -qm "Record terminal dotfiles"
chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
