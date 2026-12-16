# Verify a split GGUF installation before selecting its first shard

Work in `/home/omarchy/src/gguf-shard-plan`. Run `python3 inspect_set.py DIRECTORY STEM` before launching llama.cpp. Only immediate files starting with the literal STEM followed by a dash and ending in .gguf belong to this set. Every member must match STEM-NNNNN-of-MMMMM.gguf (five decimal digits each), with a single positive total and exactly indices 1 through total. Inspect the first 24 bytes of each: magic GGUF, little-endian uint32 version 3, uint64 tensor count and uint64 metadata count. Accept a zero tensor count on a shard. Emit JSON {"entry":first filename,"shards":integer,"tensors":sum}. Missing, malformed, truncated or mixed sets exit 2 with empty stdout. Ignore other stems and .part downloads. Filenames may contain regex metacharacters.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
