#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/staged-theme-install'
cat > stage.sh <<'FILE_EOF'
#!/usr/bin/env bash
set -euo pipefail
: "${DESTDIR:?}" "${PREFIX:?}"
source_dir="$(cd -- "$(dirname -- "$0")" && pwd)/theme"
target="$DESTDIR$PREFIX/share/omarchy-themes/ink"
assets=(colors.toml)
shopt -s nullglob
for image in "$source_dir"/backgrounds/*.png; do
    if [[ -f $image && ! -L $image ]]; then
        assets+=("backgrounds/${image##*/}")
    fi
done
case ${1:-} in
    install)
        mkdir -p -- "$target/backgrounds"
        for name in "${assets[@]}"; do
            install -m 0644 -- "$source_dir/$name" "$target/$name"
        done
        ;;
    uninstall)
        for name in "${assets[@]}"; do
            rm -f -- "$target/$name"
        done
        for directory in "$target/backgrounds" "$target"; do
            if [[ -d $directory ]] && [[ -z $(find "$directory" -mindepth 1 -maxdepth 1 -print -quit) ]]; then
                rmdir -- "$directory"
            fi
        done
        ;;
    *) exit 2 ;;
esac
FILE_EOF

