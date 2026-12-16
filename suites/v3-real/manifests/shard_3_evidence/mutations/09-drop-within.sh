set -eu
p=bin/omarchy-time-machine
grep -Fq 'EXTRA_KEEP+=(--keep-within "$value")' "$p"
sed -i 's/EXTRA_KEEP+=(--keep-within "$value")/:/' "$p"
