# Recover both sides of a conflicted Starship refresh

Starship stopped loading after a manual refresh. Resolve ~/.config/starship.toml using the three saved TOML files in ~/Recovery/starship/. base.toml is the common ancestor. Preserve every personal-only change, apply every refresh-only change, and choose the personal branch style for the one overlapping change. The new status module must appear in the prompt. Leave all three snapshots byte-for-byte unchanged. The final config should contain only the merged settings.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
