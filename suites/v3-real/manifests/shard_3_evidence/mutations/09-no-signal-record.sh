set -eu
grep -Fq 'Backup interrupted by SIGTERM' bin/omarchy-time-machine
sed -i '/trap .*Backup interrupted by SIGTERM/d' bin/omarchy-time-machine
