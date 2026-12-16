# Restore three-finger dragging without gesture conflicts

Three-finger drags on the touchpad summon the Omarchy menu. Disable the shipped default gesture set before the defaults load in ~/.config/hypr/hyprland.lua. Keep the bootstrap and every existing module in its original order. In ~/.config/hypr/input.lua enable three-finger drag (mode 1), keep natural scrolling on and leave the mouse sensitivity at 0.25.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
