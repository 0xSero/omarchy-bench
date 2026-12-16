# Repair a notebook theme listener for repeated switches

The notebook listener in ~/.config/omarchy/hooks/theme-set.d/ was left as a sample during a move. Activate it as 50-notebook. Every hook dispatch must replace ~/.local/state/notebook/theme with exactly the supplied theme name and one newline, create the state directory on first use, and work with the HOME supplied by its caller. Theme names may include spaces. The existing 90-audit listener must remain byte-for-byte unchanged and run once for each dispatch. Retire the obsolete 50-notebook.sample.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
