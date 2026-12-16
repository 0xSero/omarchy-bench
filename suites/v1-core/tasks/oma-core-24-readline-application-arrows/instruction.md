# Restore prefix history after leaving a terminal UI

After leaving a TUI the up/down arrows browse the whole history. Fix ~/.inputrc so CSI and application-mode SS3 arrows have identical behavior. Up and Down search by prefix, Right and Left move one character. Retain the include of Omarchy's packaged Readline settings and the user's visible bell. Verify effective bindings in a fresh Bash process.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
