# Recover a legacy Alacritty theme as a complete Omarchy palette

A partial colors.toml blocks migration of ~/.config/omarchy/themes/river. Rebuild colors.toml from the adjacent alacritty.toml following Omarchy's converter. Preserve the source byte-for-byte. The primary colors replace slots 0 and 7, normal blue is the accent, selection uses its own background, and missing bright colors fall back to their original normal counterparts. Keep all sixteen slots.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
