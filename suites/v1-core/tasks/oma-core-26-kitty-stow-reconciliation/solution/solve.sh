#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
config=".config/kitty/kitty.conf"
tracked="dotfiles/kitty/.config/kitty/kitty.conf"
if [[ ! -L "$config" ]]; then
  size=$(awk '$1 == "font_size" { print $2 }' "$config")
  padding=$(awk '$1 == "window_padding_width" { print $2 }' "$config")
  sed -i -e 's@~/.config/omarchy/current@~/.local/state/omarchy/current@' -e "s/^font_size .*/font_size $size/" "$tracked"
  printf 'window_padding_width %s\n' "$padding" >> "$tracked"
  ln -sfr "$tracked" "$config"
fi
