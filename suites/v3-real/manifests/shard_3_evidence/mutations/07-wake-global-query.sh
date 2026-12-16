set -eu
grep -Fq 'if [[ -z ${sleeping_slots:-} ]]; then' bin/omarchy-local-ai
sed -i 's/if \[\[ -z ${sleeping_slots:-} \]\]; then/if true; then/' bin/omarchy-local-ai
