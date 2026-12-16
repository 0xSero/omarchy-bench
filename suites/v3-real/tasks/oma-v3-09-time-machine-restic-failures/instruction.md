# Recover missing Time Machine failure records and retention settings

When my backup disk is missing, a key is unavailable, or a preparation step is interrupted, Time Machine can still show yesterday’s success or a run stuck in progress. The log opened from the failed run should explain what happened. Keep the date of the last successful backup and the logs of earlier attempts, even if I retry immediately. The next good backup should clear the failure. I also set hourly, last and within retention rules for my restore points, but forget ignores them. Honor global and destination settings alongside my existing retention policy and explain invalid optional settings in the run log.

The plugin checkout is at `/home/omarchy/omarchy-time-machine`. Keep the packaged Omarchy installation intact.
