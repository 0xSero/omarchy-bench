# Finish theme retints before a scheduled service exits

The user timer under ~/.config/systemd/user/evening-palette.{timer,service} runs at the wrong time and sometimes leaves applications on the old palette. Configure one daily run at 19:45 local time, catching up missed runs. It should activate evening-palette.service and be installable under timers.target. In the oneshot service run /usr/bin/omarchy-theme-set tokyo-night with OMARCHY_THEME_WAIT=1. The unit files are the deliverable. No running user manager is available.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
