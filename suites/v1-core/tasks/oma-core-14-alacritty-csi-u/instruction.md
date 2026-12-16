# Distinguish modified Return keys in terminal applications

A TUI started treating Shift+Return and Alt+Shift+Return as the same key. Fix ~/.config/alacritty/alacritty.toml so these two chords each have one mapping and send CSI-u 13;2u and 13;4u respectively, with a real ESC byte at the start. Keep the existing Shift+Insert paste mapping and font size.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
