# Resolve portable media playlists after a library move

Work in `/home/omarchy/src/media-playlist`. Run `python3 playlist.py FILE.m3u8`. Read UTF-8 including optional BOM and CRLF. Trim each line, skip empty lines, # comments and URI schemes. Resolve local paths against the playlist’s parent (including absolute paths), following symlinks. Emit a JSON list of canonical absolute paths of existing regular files in first-seen order, with duplicate references collapsed. Preserve internal spaces and literal percent characters.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
