# Restore natural ordering in the headless file picker

Work in `/home/omarchy/src/folio-listing`. Run `python3 listing.py DIRECTORY [--all]`. Emit immediate entry names as a JSON list. Omit leading-dot entries by default. Put real directories first; treat symbolic links, including dangling links or directory links, as non-directories. Within each group sort casefolded names naturally (digit runs compare by integer value and shorter run first on equal value). Use original spelling as the final tie-breaker.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
