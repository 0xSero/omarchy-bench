# Recover the two-phase night-light schedule

Night light never switches back to daylight. Configure exactly two hyprsunset profiles in ~/.config/hypr/hyprsunset.conf, a neutral identity at 06:30 and a temperature of 3800 K at 21:15. Start hyprsunset once with o.launch_on_start in ~/.config/hypr/autostart.lua alongside the existing clipboard sync command, also once. Do not start a graphical process during repair.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
