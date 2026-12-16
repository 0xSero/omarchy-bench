#!/bin/bash
set -euo pipefail
cd /home/omarchy/checkout
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/bin/omarchy-camera-tuning b/bin/omarchy-camera-tuning
index 3f2c243dcf80..1503da579b08 100755
--- a/bin/omarchy-camera-tuning
+++ b/bin/omarchy-camera-tuning
@@ -5,7 +5,7 @@
 # omarchy:subcommand=off — Stop and remove the userland camera relay
 # omarchy:subcommand=status — Show whether camera tuning is active and its current values
 # omarchy:subcommand=match — Print the camera tuning that matches this laptop, if any
-# omarchy:subcommand=set [key=value ...] — Override tuning values in ~/.config/omarchy/camera.conf and apply
+# omarchy:subcommand=set <key=value>... — Override tuning values in ~/.config/omarchy/camera.conf and apply
 # omarchy:subcommand=reset — Remove user overrides in ~/.config/omarchy/camera.conf and restore defaults
 # omarchy:group=camera
 # omarchy:examples=omarchy camera tuning status | omarchy camera tuning set gamma=1.5 contrast=1.05 saturation=1.4 | omarchy camera tuning reset
diff --git a/bin/omarchy-dev-font b/bin/omarchy-dev-font
index 6f227db42a38..79ef63cf1f40 100755
--- a/bin/omarchy-dev-font
+++ b/bin/omarchy-dev-font
@@ -1,7 +1,7 @@
 #!/usr/bin/python3
 # omarchy:summary=Add branded glyphs to the Omarchy icon font
-# omarchy:subcommand=list [--font PATH] — Show the marks the font carries
-# omarchy:subcommand=add <name> <svg-file-or-url> [--codepoint U+E9xx] [--font PATH] — Append a mark from a monochrome SVG
+# omarchy:subcommand=list [--font <path>] — Show the marks the font carries
+# omarchy:subcommand=add <name> <svg-file-or-url> [--codepoint <codepoint>] [--font <path>] — Append a mark from a monochrome SVG
 # omarchy:examples=omarchy dev font list | omarchy dev font add ollama https://simpleicons.org/icons/ollama.svg
 """Append monochrome SVG marks to default/fonts/omarchy/omarchy.ttf.
 
diff --git a/bin/omarchy-network-ethernet b/bin/omarchy-network-ethernet
index 4c1733fe82dd..eec393efc1bb 100755
--- a/bin/omarchy-network-ethernet
+++ b/bin/omarchy-network-ethernet
@@ -4,11 +4,11 @@
 # omarchy:group=network
 # omarchy:subcommand=status [--json] — Show Ethernet interfaces, carrier, link speed, and IP details
 # omarchy:subcommand=list [--json] — List saved Ethernet connection profiles
-# omarchy:subcommand=connect [interface|profile] [--json] — Connect an Ethernet interface or profile
+# omarchy:subcommand=connect [<interface-or-profile>] [--json] — Connect an Ethernet interface or profile
 # omarchy:subcommand=disconnect [interface] [--json] — Disconnect an Ethernet interface
-# omarchy:subcommand=dhcp [interface|profile] [--json] — Configure an Ethernet connection for automatic DHCP
-# omarchy:subcommand=static <ip/prefix> --gateway <gw> [--dns <ip,...>] [interface|profile] — Set a static IPv4 address
-# omarchy:subcommand=forget <profile|uuid> [--json] — Delete saved Ethernet connection profile(s)
+# omarchy:subcommand=dhcp [<interface-or-profile>] [--json] — Configure an Ethernet connection for automatic DHCP
+# omarchy:subcommand=static <ip/prefix> --gateway <gw> [--dns <ip,...>] [<interface-or-profile>] — Set a static IPv4 address
+# omarchy:subcommand=forget <profile-or-uuid> [--json] — Delete saved Ethernet connection profile(s)
 # omarchy:examples=omarchy network ethernet status | omarchy network ethernet connect | omarchy network ethernet static 192.168.1.50/24 --gateway 192.168.1.1 --dns 1.1.1.1 | omarchy network ethernet dhcp
 
 """Human- and agent-friendly CLI for wired Ethernet management via NetworkManager."""
diff --git a/bin/omarchy-network-wifi b/bin/omarchy-network-wifi
index 9de1dd8c0f17..beb5ac6bc9b1 100755
--- a/bin/omarchy-network-wifi
+++ b/bin/omarchy-network-wifi
@@ -8,7 +8,7 @@
 # omarchy:subcommand=scan [--json] — Rescan and list nearby Wi-Fi networks
 # omarchy:subcommand=connect <ssid> [options] — Connect to a Wi-Fi network (known, open, PSK, or enterprise)
 # omarchy:subcommand=disconnect [interface] — Disconnect the active Wi-Fi interface
-# omarchy:subcommand=forget <ssid|uuid> — Delete saved Wi-Fi connection profile(s)
+# omarchy:subcommand=forget <ssid-or-uuid> — Delete saved Wi-Fi connection profile(s)
 # omarchy:subcommand=password [interface] — Print the active Wi-Fi connection's password
 # omarchy:subcommand=band [auto|2.4|5|6] [--json] — Show or pin the Wi-Fi frequency band
 # omarchy:examples=omarchy network wifi status | omarchy network wifi list --rescan | omarchy network wifi connect "MyWiFi" --password-stdin | omarchy network wifi band 5
diff --git a/default/bash/completions b/default/bash/completions
index a603e957b0c9..3a8332f166d9 100644
--- a/default/bash/completions
+++ b/default/bash/completions
@@ -44,11 +44,26 @@ _omarchy_complete() {
     return 0
   fi
 
+  local -A hidden_files=()
+  local -a alias_files=() alias_lines=()
+  local metadata
+  while IFS= read -r -d '' file && IFS= read -r metadata; do
+    if [[ $metadata == "# omarchy:hidden=true" ]]; then
+      hidden_files["$file"]=1
+    else
+      alias_files+=("$file")
+      alias_lines+=("$metadata")
+    fi
+  done < <(grep -HZ -E '^# omarchy:(alias(es)?=|hidden=true$)' -- "$bin_dir"/omarchy* 2>/dev/null)
+
+  local has_nested=0
   local had_nullglob=0
   shopt -q nullglob && had_nullglob=1
   shopt -s nullglob
   for file in "$bin_dir/$prefix"-*; do
     [[ -f $file && -x $file ]] || continue
+    has_nested=1
+    [[ -z ${hidden_files[$file]:-} ]] || continue
     basename="${file##*/}"
     rest="${basename#"$prefix"-}"
     next="${rest%%-*}"
@@ -63,87 +78,118 @@ _omarchy_complete() {
     candidates+=("commands")
   fi
 
+  # Alias routes (# omarchy:aliases=omarchy reboot | ..., or alias= for one)
+  # have no binary of their own to be found by name, so offer the next word of
+  # each one that matches what is typed so far.
+  local a alias_line route
+  local -a route_words
+  for ((a = 0; a < ${#alias_lines[@]}; a++)); do
+    [[ -z ${hidden_files[${alias_files[a]}]:-} ]] || continue
+    alias_line="${alias_lines[a]#*omarchy:alias*=}"
+    while IFS= read -r route; do
+      read -r -a route_words <<<"$route"
+      [[ ${route_words[0]:-} == omarchy ]] || continue
+      for ((i = 1; i < COMP_CWORD; i++)); do
+        [[ ${route_words[i]:-} == "${COMP_WORDS[i]}" ]] || continue 2
+      done
+      next="${route_words[COMP_CWORD]:-}"
+      if [[ -n $next && -z ${seen[$next]:-} ]]; then
+        seen[$next]=1
+        candidates+=("$next")
+      fi
+    done <<<"${alias_line// | /$'\n'}"
+  done
+
   if [[ ${COMP_WORDS[1]:-} == "commands" ]] && (( COMP_CWORD >= 2 )); then
     candidates+=("--all" "--json" "--markdown" "--check")
   fi
 
-  if (( ${#candidates[@]} == 0 )); then
-    local command_prefix command_path first_arg_index n j
-    for ((n = COMP_CWORD - 1; n >= 0; n--)); do
-      command_prefix="omarchy"
-      for ((j = 1; j <= n; j++)); do
-        part="${COMP_WORDS[j]}"
-        [[ -z $part || $part == -* ]] && continue
-        command_prefix+="-$part"
-      done
-
-      command_path="$bin_dir/$command_prefix"
-      if [[ -x $command_path ]]; then
-        first_arg_index=$((n + 1))
-        break
-      fi
+  # A command's own arguments are offered beside any subcommands named after
+  # it: omarchy system takes logout, reboot and shutdown as well as having
+  # omarchy-system-lock and the rest as siblings.
+  local command_prefix command_path first_arg_index n j
+  for ((n = COMP_CWORD - 1; n >= 0; n--)); do
+    command_prefix="omarchy"
+    for ((j = 1; j <= n; j++)); do
+      part="${COMP_WORDS[j]}"
+      [[ -z $part || $part == -* ]] && continue
+      command_prefix+="-$part"
     done
 
-    if [[ -n ${command_path:-} && -x $command_path ]]; then
-      local args spec alt token actual alts value match current_arg_index
-      args=$(grep -m 1 '^# omarchy:args=' "$command_path" 2>/dev/null)
-      args="${args#*omarchy:args=}"
-      current_arg_index=$((COMP_CWORD - first_arg_index))
-
-      alts="${args// | /$'\n'}"
-      while IFS= read -r alt; do
-        read -r -a spec <<<"$alt"
-        match=true
-
-        for ((j = 0; j < current_arg_index; j++)); do
-          token="${spec[j]:-}"
-          actual="${COMP_WORDS[first_arg_index + j]:-}"
-          if [[ -z $token ]]; then
-            match=false
-            break
-          fi
-
-          if [[ $token == \<*\> || $token == \[*\] ]]; then
-            value="${token#<}"
-            value="${value#\[}"
-            value="${value%>}"
-            value="${value%\]}"
-            if [[ $value == *"|"* ]]; then
-              [[ " ${value//|/ } " == *" $actual "* ]] || match=false
-            fi
-          elif [[ $token != "$actual" ]]; then
-            match=false
-          fi
-        done
-
-        [[ $match == true ]] || continue
-
-        token="${spec[current_arg_index]:-}"
-        [[ -n $token ]] || continue
-
-        if [[ $token == \<*\> || $token == \[*\] ]]; then
-          value="${token#<}"
-          value="${value#\[}"
-          value="${value%>}"
-          value="${value%\]}"
-          if [[ $value == *"|"* ]]; then
-            read -r -a spec <<<"${value//|/ }"
-            for actual in "${spec[@]}"; do
-              [[ -n ${seen[$actual]:-} ]] && continue
-              seen[$actual]=1
-              candidates+=("$actual")
-            done
-          fi
-        else
-          # A choice wrapped whole in brackets, as in [off | status].
-          token=${token#\[}
-          token=${token%\]}
-          [[ -n ${seen[$token]:-} ]] && continue
-          seen[$token]=1
-          candidates+=("$token")
-        fi
-      done <<<"$alts"
+    command_path="$bin_dir/$command_prefix"
+    if [[ -x $command_path ]]; then
+      first_arg_index=$((n + 1))
+      break
     fi
+  done
+
+  # Hidden children still make this a nested route, where parent arguments do not apply.
+  if [[ -n ${command_path:-} && -x $command_path ]] && (( COMP_CWORD == first_arg_index || (has_nested == 0 && ${#candidates[@]} == 0) )); then
+    local args spec alt token actual alts unbracketed value match current_arg_index
+    local -a literal_choices
+    args=$(grep -m 1 '^# omarchy:args=' "$command_path" 2>/dev/null) || true
+    args="${args#*omarchy:args=}"
+    if [[ -z $args ]]; then
+      args=$(awk -F ' — ' '/^# omarchy:subcommand=/ && NF >= 2 { sub(/^# omarchy:subcommand=/, "", $1); print $1 }' "$command_path" 2>/dev/null) || true
+    fi
+    current_arg_index=$((COMP_CWORD - first_arg_index))
+
+    alts="${args// | /$'\n'}"
+    while IFS= read -r alt; do
+      read -r -a spec <<<"$alt"
+      match=true
+
+      for ((j = 0; j < current_arg_index; j++)); do
+        token="${spec[j]:-}"
+        actual="${COMP_WORDS[first_arg_index + j]:-}"
+        if [[ -z $token ]]; then
+          match=false
+          break
+        fi
+
+        unbracketed="${token#\[}"
+        unbracketed="${unbracketed%\]}"
+        value="${unbracketed#<}"
+        value="${value%>}"
+        if [[ $value == *"|"* ]]; then
+          [[ " ${value//|/ } " == *" $actual "* ]] || match=false
+        elif [[ $value == "$unbracketed" && $token != \[*\] && $value != "$actual" ]]; then
+          match=false
+        fi
+      done
+
+      [[ $match == true ]] || continue
+
+      token="${spec[current_arg_index]:-}"
+      [[ -n $token ]] || continue
+
+      unbracketed="${token#\[}"
+      unbracketed="${unbracketed%\]}"
+      value="${unbracketed#<}"
+      value="${value%>}"
+      # Whitespace can split a placeholder, leaving only one angle bracket.
+      if [[ $value != *"|"* && ( $value != "$unbracketed" || $token == \[*\] ) ]]; then
+        continue
+      fi
+      # A bracketed group may mix placeholders and literal choices, also when
+      # it goes on past this word, as [<code>|list|locale does.
+      [[ $token == \[* && $unbracketed != \<*\> ]] && value=$unbracketed
+      read -r -a spec <<<"${value//|/ }"
+      literal_choices=()
+      for actual in "${spec[@]}"; do
+        # A partial placeholder means this token is a fragment of a larger group.
+        case "$actual" in
+          \<*\>) continue ;;
+          *[\<\>]*) continue 2 ;;
+        esac
+        literal_choices+=("$actual")
+      done
+      for actual in "${literal_choices[@]}"; do
+        [[ -n ${seen[$actual]:-} ]] && continue
+        seen[$actual]=1
+        candidates+=("$actual")
+      done
+    done <<<"$alts"
   fi
 
   if (( ${#candidates[@]} > 0 )); then
diff --git a/test/shell.d/bash-completions-test.sh b/test/shell.d/bash-completions-test.sh
index 95a7321fe61b..eeaf224201d9 100755
--- a/test/shell.d/bash-completions-test.sh
+++ b/test/shell.d/bash-completions-test.sh
@@ -3,6 +3,99 @@
 set -euo pipefail
 
 source "$(dirname "$0")/base-test.sh"
+
+# Completes the words given, with the last one being typed, against this
+# checkout's commands, and prints the candidates one per line.
+complete_words() {
+  PATH="$ROOT/bin:$PATH" bash -c '
+    source "$1"
+    shift
+    COMP_WORDS=("$@")
+    COMP_CWORD=$(( $# - 1 ))
+    _omarchy_complete
+    printf "%s\n" "${COMPREPLY[@]}"
+  ' bash "$ROOT/default/bash/completions" "$@"
+}
+
+# omarchy system has subcommands of its own (lock, stats, ...) and also takes
+# logout, reboot and shutdown as arguments; both kinds are offered.
+system=$(complete_words omarchy system "")
+for word in lock logout reboot shutdown; do
+  grep -qx "$word" <<<"$system" || fail "omarchy system completes $word" "$system"
+done
+pass "omarchy system completes its arguments beside its subcommands"
+
+hybrid=$(complete_words omarchy toggle hybrid "")
+[[ -z $hybrid ]] || fail "hidden nested commands exclude both their name and parent choices" "$hybrid"
+pass "hidden nested commands exclude both their name and parent choices"
+
+flag=$(complete_words omarchy toggle test-feature "")
+for word in toggle on off; do
+  grep -qx "$word" <<<"$flag" || fail "feature flags still complete the $word action" "$flag"
+done
+pass "feature flags still complete their actions"
+
+# omarchy reboot is an alias route with no binary of its own.
+re=$(complete_words omarchy re)
+grep -qx reboot <<<"$re" || fail "omarchy re completes the reboot alias" "$re"
+grep -qx restart <<<"$re" || fail "omarchy re still completes restart" "$re"
+# Some commands spell a single route as omarchy:alias=.
+plugin=$(complete_words omarchy plugin "")
+for word in install rm; do
+  grep -qx "$word" <<<"$plugin" || fail "omarchy plugin completes the $word alias" "$plugin"
+done
+pass "alias routes complete like commands"
+
+models=$(complete_words omarchy models "")
+grep -qx "use" <<<"$models" || fail "omarchy models completes declared subcommands" "$models"
+! grep -qxE 'launchers|warmup' <<<"$models" || fail "omarchy models hides internal subcommands" "$models"
+pass "declared subcommands complete and hidden commands are omitted"
+
+recipe=$(complete_words omarchy models use best "")
+grep -qx "image" <<<"$recipe" || fail "omarchy models use best completes model types" "$recipe"
+pass "declared subcommands complete their own arguments"
+
+peer=$(complete_words omarchy models link setup "")
+camera=$(complete_words omarchy camera set "")
+camera_more=$(complete_words omarchy camera set brightness=0 "")
+tuning=$(complete_words omarchy camera tuning set "")
+[[ -z $peer && -z $camera && -z $camera_more && -z $tuning ]] ||
+  fail "free-form placeholders are not offered as completions" "$peer $camera $camera_more $tuning"
+pass "free-form placeholders are not offered as completions"
+
+local_model=$(complete_words omarchy agent resume set --agent pi --local-model "")
+[[ -z $local_model ]] || fail "a pipe joining options does not complete a placeholder or another option" "$local_model"
+pass "a pipe joining options does not complete a placeholder or another option"
+
+formats=$(complete_words omarchy region formats "" | sort)
+[[ $formats == $'default\nlist' ]] ||
+  fail "a choice group completes literals and skips placeholders" "$formats"
+pass "a choice group completes literals and skips placeholders"
+
+language=$(complete_words omarchy language "")
+grep -qx list <<<"$language" && grep -qx locale <<<"$language" ||
+  fail "a choice group that goes on past its first word still completes its literals" "$language"
+pass "a choice group that goes on past its first word still completes its literals"
+
+font=$(complete_words omarchy dev font list --font "")
+font_codepoint=$(complete_words omarchy dev font add mark mark.svg --codepoint "")
+[[ -z $font && -z $font_codepoint ]] ||
+  fail "font options leave paths and codepoints to default completion" "$font $font_codepoint"
+pass "font options leave paths and codepoints to default completion"
+
+ethernet=$(complete_words omarchy network ethernet connect "")
+eth_profile=$(complete_words omarchy network ethernet forget "")
+wifi_profile=$(complete_words omarchy network wifi forget "")
+[[ -z $ethernet && -z $eth_profile && -z $wifi_profile ]] ||
+  fail "network commands omit placeholder names" "$ethernet $eth_profile $wifi_profile"
+pass "network commands omit placeholder names"
+
+bluetooth=$(complete_words omarchy bluetooth "")
+for word in on off toggle; do
+  grep -qx "$word" <<<"$bluetooth" || fail "omarchy bluetooth completes $word" "$bluetooth"
+done
+pass "bare choices complete separately"
+
 source "$ROOT/default/bash/completions"
 export PATH="$ROOT/bin:$PATH"
 
UPSTREAM_PATCH
