# Stage theme assets for Arch packaging with a reversible installer

Work in `/home/omarchy/src/staged-theme-install`. Maintain the theme packager under this directory. `bash stage.sh install|uninstall` receives DESTDIR (an existing staging directory) and PREFIX (absolute install prefix, e.g. /usr or /opt/Omarchy Tools). Install only colors.toml and regular, non-symlink *.png assets directly in theme/backgrounds/ into $DESTDIR$PREFIX/share/omarchy-themes/ink/ with the same relative paths, mode 0644. A matching existing file is a supported reinstall. Uninstall removes only those packaged names; preserve unrelated files and directories and prune empty ink/backgrounds and ink. Both actions must be repeatable, honor spaces in paths, work from any current directory and leave the source tree unchanged. Do all work under DESTDIR.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
