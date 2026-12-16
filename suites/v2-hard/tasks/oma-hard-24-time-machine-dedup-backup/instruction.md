# Missing blocks after Time Machine retention runs
Restoring a retained snapshot sometimes fails after the weekly cleanup. Duplicate files make the usage report drift and an interrupted cleanup leaves phantom snapshots. Repair the offline snapshot store.

`python backup.py REPO snapshot SOURCE UTC` snapshots regular files recursively in sorted POSIX-relative order, omitting symlinks. UTC is a unique ISO timestamp YYYY-MM-DDTHH:MM:SSZ and is the snapshot ID. Fixed 4096-byte blocks live at objects/<lowercase-sha256>. Empty files have zero blocks. `stats` returns JSON {snapshots:[sorted IDs],refs:{hash:count}} counting every live block occurrence. `prune HOURS DAYS WEEKS` keeps the union of the newest snapshot in each of the latest N distinct occupied UTC hours, calendar days and ISO weeks respectively. Zero disables a tier. Prune reclaims precisely unreferenced objects.

`restore ID DEST` creates a new directory containing byte-exact files, or fails without publishing DEST if any required object is missing or corrupt. All commands serialize on a repository. The maintenance service may kill prune at the documented failpoint BACKUP_STOP=after-index (exit 73 after committing retention but before reclaiming objects). The next command must recover before reporting results. Existing snapshots are immutable.

The plugin checkout is at `/home/omarchy/time-machine-dedup-backup`. Preserve the existing public interfaces, passing unit tests, and packaged files under `/usr/share/omarchy/`. Run the project offline.
