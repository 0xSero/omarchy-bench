# User unit picker loses targets and actions

Running uuctl without arguments rejects the menu choice even though Walker is installed. If I explicitly choose a menu, my ordinary user targets are missing. The actions offered for some units include commands that systemd refuses.

I want to select my own targets alongside services, use the usual filtered or all-units view, and see actions that work for the selected unit's type, active state and manual-start/stop settings. System session targets belong in the all-units view and block-device targets have no place in this picker.

The checkout is at `/home/omarchy/uwsm`.
