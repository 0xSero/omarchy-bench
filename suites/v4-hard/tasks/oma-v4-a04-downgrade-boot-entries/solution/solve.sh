#!/bin/bash
set -euo pipefail
cd /home/omarchy/checkout
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/bin/omarchy-boot-rebuild b/bin/omarchy-boot-rebuild
index 8b71c80e68c8..6dab57c021b7 100755
--- a/bin/omarchy-boot-rebuild
+++ b/bin/omarchy-boot-rebuild
@@ -27,12 +27,18 @@ MODULES=${OMARCHY_BOOT_MODULES:-/usr/lib/modules}
 MKINITCPIO=${OMARCHY_BOOT_MKINITCPIO:-/usr/bin/mkinitcpio}
 declare -A PREBUILT=()
 
+# Only the kernel package owns modules.builtin (pkgbase may be the aarch64 shim's, the directory
+# also the headers'); the copy kernel-modules-hook restores has no owner. Nothing owned: keep all.
 installed_kernels() {
-  local pkgbase
+  local pkgbase dir all=() owned=()
   for pkgbase in "$MODULES"/*/pkgbase; do
-    [[ -f $pkgbase ]] && printf '%s %s\n' "$(<"$pkgbase")" "$(basename "$(dirname "$pkgbase")")"
+    [[ -f $pkgbase ]] || continue
+    dir=${pkgbase%/pkgbase}
+    all+=("$(<"$pkgbase") ${dir##*/}")
+    if pacman -Qo -- "$dir/modules.builtin" &>/dev/null; then owned+=("${all[-1]}"); fi
   done
-  return 0
+  ((${#owned[@]})) || owned=("${all[@]}")
+  ((${#owned[@]} == 0)) || printf '%s\n' "${owned[@]}"
 }
 
 rebuild_limine() {
diff --git a/bin/omarchy-boot-sync b/bin/omarchy-boot-sync
index 0e8086224880..755f5260cc31 100755
--- a/bin/omarchy-boot-sync
+++ b/bin/omarchy-boot-sync
@@ -208,12 +208,19 @@ current_image() {
   return 0
 }
 
-# Installed kernels of a root, by package name.
+# Installed kernels of a root: those whose modules.builtin the root's database says a package
+# owns, not the copy kernel-modules-hook restores. Nothing owned means it can't tell: keep all.
 root_kernels() {
-  local root=$1 pkgbase
-  for pkgbase in "$root"/usr/lib/modules/*/pkgbase; do
-    if [[ -f $pkgbase ]]; then printf '%s %s\n' "$(<"$pkgbase")" "$(basename "$(dirname "$pkgbase")")"; fi
-  done | sort -u
+  local root=$1 pkgbase dir all=() owned=() db=()
+  [[ ${root%/} == "" ]] || db=(--dbpath "${root%/}/var/lib/pacman")
+  for pkgbase in "${root%/}"/usr/lib/modules/*/pkgbase; do
+    [[ -f $pkgbase ]] || continue
+    dir=${pkgbase%/pkgbase}
+    all+=("$(<"$pkgbase") ${dir##*/}")
+    if pacman --root "$root" "${db[@]}" -Qo -- "$dir/modules.builtin" &>/dev/null; then owned+=("${all[-1]}"); fi
+  done
+  ((${#owned[@]})) || owned=("${all[@]}")
+  ((${#owned[@]} == 0)) || printf '%s\n' "${owned[@]}" | sort -u
 }
 
 preferred_kernel() {
diff --git a/test/shell.d/boot-rebuild-test.sh b/test/shell.d/boot-rebuild-test.sh
index bbe5590decd6..8b8e35a27dbf 100644
--- a/test/shell.d/boot-rebuild-test.sh
+++ b/test/shell.d/boot-rebuild-test.sh
@@ -38,11 +38,16 @@ cat >"$test_tmp/bin/omarchy-boot-backend" <<'SH'
 #!/bin/bash
 echo systemd-boot
 SH
+cat >"$test_tmp/bin/pacman" <<'SH'
+#!/bin/bash
+[[ $1 == "-Qo" && $2 == "--" && $3 == */modules.builtin && -f ${3%modules.builtin}.owned ]]
+SH
 chmod +x "$test_tmp/bin/"*
 
 for kernel in linux-omarchy:7.2.1 linux-lts:6.12.9; do
   mkdir -p "$test_tmp/modules/${kernel#*:}"
   echo "${kernel%%:*}" >"$test_tmp/modules/${kernel#*:}/pkgbase"
+  touch "$test_tmp/modules/${kernel#*:}/.owned"
   printf 'k\n' >"$test_tmp/modules/${kernel#*:}/vmlinuz"
 done
 printf 'from the image\n' >"$test_tmp/prebuilt.img"
@@ -90,6 +95,15 @@ for bad in "" linux-omarchy "=$test_tmp/prebuilt.img" "linux-omarchy="; do
 done
 pass "--initramfs needs PKGBASE=FILE"
 
+mkdir -p "$test_tmp/modules/7.2.2"
+echo linux-omarchy >"$test_tmp/modules/7.2.2/pkgbase"
+printf 'old kernel\n' >"$test_tmp/modules/7.2.2/vmlinuz"
+rebuild --pacman-install <<<"usr/lib/modules/7.2.1/vmlinuz" ||
+  fail "the pacman rebuild runs after a kernel downgrade" "$(cat "$test_tmp/out")"
+[[ $(<"$test_tmp/calls") == $(printf '%s\n' "mkinitcpio 7.2.1" "import linux-omarchy 7.2.1 built for 7.2.1" sync) ]] ||
+  fail "the pacman rebuild imports only the installed version, not the restored running kernel" "$(cat "$test_tmp/calls")"
+pass "the pacman rebuild imports only the installed kernel after a downgrade"
+
 # omarchy-boot-switch install hands its --initramfs options to the rebuild.
 awk '
   /^[a-z_]+\(\) \{/ { copying = 1 }
diff --git a/test/shell.d/boot-sync-test.sh b/test/shell.d/boot-sync-test.sh
index adcf59a73c22..949e96059e59 100644
--- a/test/shell.d/boot-sync-test.sh
+++ b/test/shell.d/boot-sync-test.sh
@@ -20,7 +20,12 @@ done
 [[ " $* " != *" --linux="* ]] || echo "$*" >>"$UKIFY_LOG"
 printf 'uki\n' >"$out"
 SH
-chmod +x "$test_tmp/bin/ukify"
+cat >"$test_tmp/bin/pacman" <<'SH'
+#!/bin/bash
+path=${@: -1}
+[[ $1 == "--root" && " $* " == *" --dbpath ${2%/}/var/lib/pacman -Qo -- "* && $path == "$2"/usr/lib/modules/*/modules.builtin && -f ${path%modules.builtin}.owned ]]
+SH
+chmod +x "$test_tmp/bin/ukify" "$test_tmp/bin/pacman"
 
 ns=01234567
 file_of() { echo "omarchy-$ns-$1.efi"; }
@@ -37,6 +42,7 @@ add_image() {
 install_kernel() {
   mkdir -p "$1/usr/lib/modules/$3"
   echo "$2" >"$1/usr/lib/modules/$3/pkgbase"
+  touch "$1/usr/lib/modules/$3/.owned"
 }
 
 # A snapshot of a root, pinned to an image.
@@ -81,6 +87,29 @@ sync_boot
 [[ ! -d $test_tmp/store/images/lts ]] || fail "the removed kernel's unpinned image goes"
 pass "a kernel that is no longer installed leaves the default and the store"
 
+new_machine
+sync_boot
+add_snapshot "$test_tmp/top/@" 12 live
+add_image replacement linux-omarchy 7.1
+ln -sfn ../images/replacement "$test_tmp/store/current/linux-omarchy"
+rm "$test_tmp/top/@/usr/lib/modules/7.2/.owned"
+install_kernel "$test_tmp/top/@" linux-omarchy 7.1
+sync_boot
+[[ $(<"$test_tmp/esp/loader/loader.conf") == "default $(file_of replacement)" ]] ||
+  fail "loader.conf follows the installed kernel, not the snapshot-only image" "$(cat "$test_tmp/esp/loader/loader.conf")"
+[[ $(awk '$1 == "omarchy" { print $2 }' "$test_tmp/store/entries") == "$(file_of replacement)" ]] ||
+  fail "the replacement image has exactly one live entry" "$(cat "$test_tmp/store/entries")"
+pass "a restored running kernel does not keep the loader default on the old image"
+
+# A database that owns no kernel at all can't tell installed from restored, so
+# every kernel stays rather than none.
+new_machine
+rm "$test_tmp/top/@/usr/lib/modules/7.2/.owned"
+sync_boot
+[[ $(<"$test_tmp/esp/loader/loader.conf") == "default $(file_of live)" ]] ||
+  fail "a root whose database owns no kernel keeps its kernel" "$(cat "$test_tmp/esp/loader/loader.conf")"
+pass "a root whose database owns no kernel keeps every kernel"
+
 # A root that shows no kernels is a mount gone wrong: nothing is dropped.
 new_machine
 rm -rf "$test_tmp/top/@/usr/lib/modules"
UPSTREAM_PATCH
