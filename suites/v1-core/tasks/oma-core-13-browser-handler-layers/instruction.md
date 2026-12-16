# Separate the desktop URL router from the user’s browser choice

Clicks from a Hyprland app should go through omarchy-browser.desktop, which delegates to the user's real default browser. Fix the HTTP and HTTPS handlers in ~/.config/hyprland-mimeapps.list and ~/.config/mimeapps.list accordingly. Firefox is the generic browser and text/html handler. Preserve the generic PDF viewer and the Hyprland PNG viewer. Desktop-specific overrides should only cover the two schemes and the existing PNG choice.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
