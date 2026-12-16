# Recover a multilingual Fcitx group without stealing Ctrl+Space

Restore the Writing group in ~/.config/fcitx5/profile with US keyboard first, then Pinyin, then Hangul. The group layout is us and its default engine is pinyin. Preserve Hangul's positional us override, leaving the other two item overrides empty. Keep Writing first in group order. In ~/.config/fcitx5/config start inactive for Latin input and release Control+space for tmux. Keep Hangul and Zenkaku_Hankaku as its two trigger keys in that order, numbered continuously from zero, and retain Shift_L as the alternate trigger.

User configs live under /home/omarchy. Paths beginning with ~/ refer to this account. /usr/share/omarchy/ must NEVER be modified. Work offline. The sandbox has no running graphical session.
