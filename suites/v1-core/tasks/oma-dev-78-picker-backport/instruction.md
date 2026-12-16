# Backport the picker export without losing release ordering

Work in `/home/omarchy/src/picker-backport`. The local Git repository has branches release and upstream-json. Backport the single tip commit from upstream-json onto release as one ordinary commit on top of release-base. Resolve its picker.py conflict while keeping release’s stable casefolded name order and hidden-name filtering. The upstream export.py CLI accepts names as separate arguments and prints JSON objects with a name field in a list; retain that interface. Keep both source refs (upstream-json and release-base) intact, leave a clean worktree on release, and retain standard cherry-pick -x provenance in the commit message. No remote is needed.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
