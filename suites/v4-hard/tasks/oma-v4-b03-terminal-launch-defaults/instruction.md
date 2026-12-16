# My terminal opens without the requested command

My session uses xdg-terminals.list to select a terminal. The entry has no command separator of its own. With a line such as `/execarg_default:work.desktop:--run`, launching a command with `uwsm app -T` still passes `-e` and the terminal refuses it.

Honor the selected terminal's configuration the same way across desktop-specific, user, and system lists. The higher-priority setting should win, including when it deliberately asks for no separator. Terminals that declare their own option or have no special configuration should keep working.

The checkout is at `/home/omarchy/uwsm`.
