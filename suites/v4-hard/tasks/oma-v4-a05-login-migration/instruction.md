Moving an existing installation from SDDM to greetd loses the automatic login I already had. I can reproduce it with a vendor setting and a differently named local drop-in. Other machines remember the wrong user when the main config clears a previous setting.

After the migration, the greeter and automatic session should reflect the effective SDDM configuration. If automatic login was off, the greeter should still remember the last user. Re-running the import should give the same result.
