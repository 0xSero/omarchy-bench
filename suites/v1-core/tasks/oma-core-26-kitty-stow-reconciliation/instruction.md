# Reconcile a detached Kitty config with its dotfiles checkout

The home config at ~/.config/kitty/kitty.conf became a regular file. It holds a newer font size and padding, while ~/dotfiles/kitty/.config/kitty/kitty.conf holds the owner's shortcut and font family. Reconcile both into the tracked file, keep its original comment, and update the only theme include to the active 4.6 state path. Replace the loose file with a relative symlink to the tracked file. Leave the existing Git commit and index intact and keep the unrelated tracked notes file untouched. The only working-tree edit in ~/dotfiles should be the Kitty configuration.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
