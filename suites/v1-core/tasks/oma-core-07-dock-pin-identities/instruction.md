# Consolidate dock pins after importing desktop launchers

Only the dock pins in ~/.config/omarchy/shell.json are broken. Strip the .desktop suffix from imported IDs, drop the retired obsolete-app, and retain the first occurrence of each remaining ID in the original order. Keep the space in the personal web app ID. Preserve the existing ~/.local/share/applications/Ops Room.desktop byte-for-byte and all other shell settings.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
