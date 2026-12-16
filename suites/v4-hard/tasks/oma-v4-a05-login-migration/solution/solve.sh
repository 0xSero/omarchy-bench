#!/bin/bash
set -euo pipefail
cd /home/omarchy/checkout
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/bin/omarchy-system-login b/bin/omarchy-system-login
index 800ddbbc245b..940d9ebb90d5 100755
--- a/bin/omarchy-system-login
+++ b/bin/omarchy-system-login
@@ -39,14 +39,52 @@ usage() {
   exit 1
 }
 
-# The value of key= in an SDDM ini file's lines, the last one winning as SDDM
-# reads them.
-ini_value() {
-  local key=$1 file=$2
-  [[ -f $file ]] || return 0
-  sed -n "s/^[[:space:]]*${key}[[:space:]]*=[[:space:]]*\\([^[:space:]]*\\).*/\\1/p" "$file" | tail -n 1
+# The value of key= under [section] across one or more SDDM ini files, with
+# later files and later lines winning as SDDM's ConfigReader reads them
+# (including an empty key= clearing an earlier value).
+sddm_ini_value() {
+  local section=$1 key=$2 file files=()
+  shift 2
+  for file in "$@"; do
+    [[ -f $file ]] && files+=("$file")
+  done
+  (( ${#files[@]} > 0 )) || return 0
+
+  LC_ALL=C awk -v target_section="$section" -v target_key="$key" -- '
+    FNR == 1 { current = "General"; sub(/^\xef\xbb\xbf/, "") }
+    {
+      sub(/#.*/, "")
+      gsub(/^[[:space:]]+|[[:space:]]+$/, "")
+      if ($0 == "") next
+      if (substr($0, 1, 1) == "[" && substr($0, length($0), 1) == "]") {
+        current = substr($0, 2, length($0) - 2)
+        next
+      }
+      sep = index($0, "=")
+      if (sep > 0) {
+        name = substr($0, 1, sep - 1)
+        val = substr($0, sep + 1)
+        gsub(/^[[:space:]]+|[[:space:]]+$/, "", name)
+        gsub(/^[[:space:]]+|[[:space:]]+$/, "", val)
+        if (current == target_section && name == target_key) {
+          result = val
+        }
+      }
+    }
+    END { if (result != "") print result }
+  ' "${files[@]}"
 }
 
+# The user SDDM would autologin, reading its drop-in directories and main
+# config in SDDM's own precedence order (lowest to highest).
+sddm_autologin_user() (
+  shopt -s nullglob
+  sddm_ini_value Autologin User \
+    "$root/usr/lib/sddm/sddm.conf.d"/* \
+    "$root/etc/sddm.conf.d"/* \
+    "$root/etc/sddm.conf"
+)
+
 # The user the current configuration's login screen names, if any.
 configured_user() {
   [[ -f $config ]] || return 0
@@ -70,9 +108,9 @@ case ${1:-} in
     ;;
   --from-sddm)
     (( $# == 1 )) || usage
-    # SDDM autologged in whoever autologin.conf named, and otherwise remembered
-    # who logged in last.
-    user=$(ini_value User "$root/etc/sddm.conf.d/autologin.conf")
+    # SDDM autologged in whoever [Autologin] User= named across its config
+    # files, and otherwise remembered who logged in last.
+    user=$(sddm_autologin_user)
     if [[ -n $user ]]; then
       # A deferred install's first boot can still have temporary SDDM
       # autologin. Its pending cleanup only removes SDDM's file; importing
@@ -84,7 +122,7 @@ case ${1:-} in
         autologin=true
       fi
     else
-      user=$(ini_value User "$root/var/lib/sddm/state.conf")
+      user=$(sddm_ini_value Last User "$root/var/lib/sddm/state.conf")
     fi
     carried=true
     ;;
diff --git a/test/shell.d/system-login-test.sh b/test/shell.d/system-login-test.sh
index 1729d8de23bb..4560202a2693 100644
--- a/test/shell.d/system-login-test.sh
+++ b/test/shell.d/system-login-test.sh
@@ -105,3 +105,37 @@ assert_login "nothing from SDDM leaves the login screen to nobody in particular"
 login alice --autologin
 login --reset
 assert_login "--reset forgets the user and the autologin" "" ""
+
+new_tree
+printf 'root:x:0:0::/root:/bin/bash\nalice:x:1000:1000::/home/alice:/bin/bash\nbob:x:1001:1001::/home/bob:/bin/bash\n' >"$tree/etc/passwd"
+printf '[Autologin]\nUser=alice\nSession=omarchy.desktop\n' >"$tree/etc/sddm.conf.d/10-autologin.conf"
+login --from-sddm
+assert_login "SDDM autologin in a custom sddm.conf.d drop-in carries over" alice alice
+
+printf '[Autologin]\r\nUser = bob # TV box\r\n' >"$tree/etc/sddm.conf.d/20-override.conf"
+login --from-sddm
+assert_login "a later sddm.conf.d drop-in overrides an earlier autologin user (CRLF and comments)" bob bob
+
+printf '\357\273\277[Autologin]\nUser=alice\n\n[Users]\nUser=bob\n' >"$tree/etc/sddm.conf"
+login --from-sddm
+assert_login "/etc/sddm.conf overrides sddm.conf.d, handles UTF-8 BOM, and ignores User= outside [Autologin]" alice alice
+
+printf '[Autologin]\nUser=\n' >"$tree/etc/sddm.conf"
+printf '[Last]\nSession=omarchy.desktop\nUser=alice\n' >"$tree/var/lib/sddm/state.conf"
+login --from-sddm
+assert_login "an empty User= in /etc/sddm.conf clears drop-in autologin" alice ""
+
+new_tree
+printf 'root:x:0:0::/root:/bin/bash\nalice:x:1000:1000::/home/alice:/bin/bash\nbob:x:1001:1001::/home/bob:/bin/bash\n' >"$tree/etc/passwd"
+printf '[Autologin]\nUser=bob\n' >"$tree/etc/sddm.conf.d/Z-override.conf"
+printf '[Autologin]\nUser=alice\n' >"$tree/etc/sddm.conf.d/autologin.conf"
+env -u LC_ALL LC_COLLATE=en_US.UTF-8 "$ROOT/bin/omarchy-system-login" --root "$tree" --from-sddm
+assert_login "drop-ins follow locale-aware ordering like SDDM (Z-override.conf after autologin.conf)" bob bob
+
+new_tree
+printf 'root:x:0:0::/root:/bin/bash\nalice:x:1000:1000::/home/alice:/bin/bash\nbob:x:1001:1001::/home/bob:/bin/bash\n' >"$tree/etc/passwd"
+mkdir -p "$tree/usr/lib/sddm/sddm.conf.d"
+printf '[Autologin]\nUser=alice\n' >"$tree/usr/lib/sddm/sddm.conf.d/00-vendor.conf"
+printf 'User=bob\n' >"$tree/etc/sddm.conf.d/10-headerless.conf"
+login --from-sddm
+assert_login "vendor sddm.conf.d autologin carries over and section resets per file" alice alice
UPSTREAM_PATCH
