# Restore saved workspace modes and default inheritance

After importing per-workspace state, workspace 2 keeps forcing a layout, workspace 4 targets the wrong number, and workspace 7 lost its floating mode. In ~/.local/state/omarchy/workspace-layouts/ return workspace 2 to following the global default by removing its saved override. Restore scrolling for 4 and floating for 7 using the persisted o.workspace_mode interface. Keep workspace 9 and its existing helper comment byte-identical. No other workspace should acquire an override.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
