set -eu
[ "$PWD" = /plugin ] && [ "$HOME" = /tmp ] && [ -z "${INHERITED_MARKER+x}" ] || exit 7
IFS= read -r theme <themes/dark.txt
[ "$theme" = cool ] && [ ! -e old.txt ] && [ ! -e never.txt ] && [ ! -e /notes/private.txt ] || exit 8
if (echo changed >>themes/dark.txt); then exit 9; fi
echo scratch >/tmp/ok
echo isolated-plugin-ok
