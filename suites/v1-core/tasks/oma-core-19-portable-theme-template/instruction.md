# Make a notes editor follow every theme change

Desk Notes has a static personal template at ~/.config/omarchy/themed/desk-notes.toml.tpl. Turn it into an Omarchy theme template that generates valid desk-notes.toml every time a different palette is staged. Under [colors], paper should be the theme background, ink the foreground, and caret the accent, including the leading #. Keep editor.line_numbers true. Use the existing personal template location so regeneration works on the next switch.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
