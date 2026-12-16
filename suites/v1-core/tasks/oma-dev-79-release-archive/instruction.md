# Build byte-reproducible plugin release archives

Work in `/home/omarchy/src/release-archive`. Run `python3 pack.py PROJECT OUTPUT.tar.gz`. PROJECT/release.json contains {"files":[relative paths]}. Package exactly those distinct regular files under their relative POSIX names in lexical order, without directory members. Source entries are ordinary files, with spaces and Unicode allowed. Use mode 0755 when any execute bit is set and 0644 otherwise; use numeric uid/gid 0, empty user/group names, and integer SOURCE_DATE_EPOCH for tar member and gzip timestamps. The gzip header must omit the output filename. Two builds must be byte-identical across output names, input mtimes, duplicate declarations and manifest order. No dependency downloads.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
