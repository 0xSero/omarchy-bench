# Reunite a web app launcher with its dock window

The Field Map launcher opens an old origin and the dock shows a second icon. In ~/.local/share/applications/Field Map.desktop set Exec to pass https://maps.example.test/trail/view?mode=sat&layer=paths as one URL argument to omarchy-launch-webapp. Set StartupWMClass to the value Omarchy derives for that URL. Keep the launcher name, icon, Application type and non-terminal behavior. The result must validate as a desktop entry.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
