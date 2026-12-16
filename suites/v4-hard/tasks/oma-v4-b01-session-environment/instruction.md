# UWSM drops my session environment

After I left an unfinished shell fragment in my session configuration, variables from the files after it disappeared. I can also reproduce unexpected values by leaving my editor's backup or a disabled example beside a real drop-in. A fragment whose filename contains a line break is skipped.

Starting the session should still load valid fragments in the usual system, user, and desktop-specific order. A malformed file should contribute nothing, even when its first few lines are valid. Backup, disabled, broken and sample files should stay inactive.

The checkout is at `/home/omarchy/uwsm`.
