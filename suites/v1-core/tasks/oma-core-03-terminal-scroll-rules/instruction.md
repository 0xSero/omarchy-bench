# Scope touchpad scroll speed to terminal windows

A global rule in ~/.config/hypr/input.lua slows every application. Use Omarchy’s o.window class rules to make touchpad scrolling 0.2 for com.mitchellh.ghostty and 1.5 for both Alacritty and kitty. Other classes must inherit the default, including similarly named apps. Keep global mouse sensitivity 0.15. The class patterns are full-match regular expressions.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
