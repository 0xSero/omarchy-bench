# Restore the current wallpaper and its per-theme memory

River is active, but the wallpaper points to its old staging directory and changes back after switching away. Point ~/.local/state/omarchy/current/background at the actual 02-blue-hour.png under ~/.config/omarchy/backgrounds/river. Repair the river entry in ~/.local/state/omarchy/theme-backgrounds/ to contain the absolute asset path on one line. Keep the active theme name, both image files, and sand's choice intact. The current-background helper should report Blue Hour.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
