# Recover a customized Quattro bar after refresh

A Quattro refresh reset the widget layout in ~/.config/omarchy/shell.json. Recover all section order and inline widget settings from ~/Recovery/before-refresh.json. The power widget was added after the snapshot and must still follow the recovered right-hand widgets. Preserve every current setting outside bar.layout, including the dock and bar background. Leave the recovery file byte-for-byte intact.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
