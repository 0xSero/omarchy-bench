set -eu
p=Model.js
grep -Fq 'names.slice(0, 2).join(", ")' "$p"
sed -i 's/names.slice(0, 2).join(", ")/"another program"/' "$p"
