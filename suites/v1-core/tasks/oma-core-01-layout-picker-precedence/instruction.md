# Restore the keyboard picker as the layout authority

The desktop picker shows a bilingual layout but each reload returns to US International. Set ~/.config/omarchy/keyboard-layouts to US Dvorak followed by plain German, with variants aligned to both layouts. Remove layout and variant overrides from ~/.config/hypr/input.lua so later picker choices can take effect. Keep the personal 35 Hz repeat rate and 220 ms delay.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
