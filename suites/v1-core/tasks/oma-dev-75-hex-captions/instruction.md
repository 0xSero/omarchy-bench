# Convert timed dictation segments into clean subtitle cues

Work in `/home/omarchy/src/hex-captions`. Run `python3 captions.py` with a JSON array on stdin. Each Hex export segment has integer start_ms, end_ms and string text. Trim and collapse whitespace in text, discard empty text, clamp start to zero, then sort by clamped start preserving input order for ties. For each segment clamp its start to the end of the last emitted cue and discard it if end_ms <= adjusted start. Emit SRT in UTF-8 with sequential numbering, HH:MM:SS,mmm timestamps, one blank line between cues and a final newline for nonempty output. Empty output is zero bytes.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
