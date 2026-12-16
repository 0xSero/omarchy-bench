# Desktop launches lose literal arguments

A desktop entry that works from my graphical launcher sends different arguments when opened with `uwsm app`. For example, an argument written as `"two\swords"` arrives with the escape still in it, and an empty quoted argument can disappear. I see the same trouble launching an action from a desktop file. The application's name also appears with literal escapes in the launch description.

Please make desktop launches respect desktop-entry escaping and quoting, including the displayed name and field codes. A malformed command containing unquoted reserved punctuation should be rejected before the app starts.

The checkout is at `/home/omarchy/uwsm`.
