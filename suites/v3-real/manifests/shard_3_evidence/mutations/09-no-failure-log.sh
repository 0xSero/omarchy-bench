set -eu
p=bin/omarchy-time-machine
grep -q 'printf.*Backup failed: %s.*>>' "$p"
sed -i '/printf.*Backup failed: %s.*>>/d' "$p"
