#!/bin/bash
set -euo pipefail
cd /home/omarchy/checkout
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/bin/omarchy-audio-output-volume b/bin/omarchy-audio-output-volume
index 9c4cdf1d4b40..4129b8e5d3b5 100755
--- a/bin/omarchy-audio-output-volume
+++ b/bin/omarchy-audio-output-volume
@@ -20,14 +20,26 @@ if [[ -z $sink ]]; then
   exit 1
 fi
 
-# pactl reports the same percentage scale wpctl does (both are the raw volume
-# over PA_VOLUME_NORM), so the OSD reads identically either way.
 # pactl translates its labels and yes/no; parse them in the C locale.
-volume_percent() {
-  local line
+read_volume() {
+  local line channel raw
+  local -a channels
   line=$(LC_ALL=C pactl get-sink-volume "$sink" 2>/dev/null) || return
   line=${line%%$'\n'*}
-  [[ $line =~ ([0-9]+)% ]] && printf '%s\n' "${BASH_REMATCH[1]}"
+  IFS=, read -r -a channels <<<"${line#Volume:}"
+
+  channel_volumes=()
+  peak=-1
+  for channel in "${channels[@]}"; do
+    [[ $channel =~ ^[[:space:]]*[^:]+:[[:space:]]+([0-9]+)[[:space:]]+/[[:space:]]+([0-9]+)% ]] || return 1
+    raw=${BASH_REMATCH[1]}
+    channel_volumes+=("$raw")
+    if ((raw > peak)); then
+      peak=$raw
+      percent=${BASH_REMATCH[2]}
+    fi
+  done
+  ((peak >= 0))
 }
 
 volume_muted() {
@@ -52,7 +64,7 @@ if [[ $action == "mute-toggle" ]]; then
   printf '%s\n' "$now" >"$debounce_file"
 
   pactl set-sink-mute "$sink" toggle
-  percent=$(volume_percent)
+  read_volume || percent=0
   if volume_muted || ((${percent:-0} == 0)); then
     icon="volume-muted"
   else
@@ -62,22 +74,33 @@ elif [[ $action =~ ^([+-])([0-9]+)$ ]]; then
   direction="${BASH_REMATCH[1]}"
   step="${BASH_REMATCH[2]}"
 
-  current="$(volume_percent)"
-  if [[ -z $current ]]; then
+  if ! read_volume; then
     echo "Could not read volume for $sink." >&2
     exit 1
   fi
 
   if [[ $direction == "+" ]]; then
-    next=$((current + step))
+    next=$((percent + step))
     ((next <= 100)) || next=100
   else
-    next=$((current - step))
+    next=$((percent - step))
     ((next >= 0)) || next=0
   fi
 
-  pactl set-sink-mute "$sink" 0
-  pactl set-sink-volume "$sink" "${next}%"
+  if ((peak == 0 || ${#channel_volumes[@]} > 31)); then
+    # A silent sink has no channel ratio to scale, and pactl takes at most 31 separate values.
+    volumes=("${next}%")
+  else
+    # pactl accepts one raw volume per channel in channel-map order.
+    target=$((next * 65536 / 100)) # PA_VOLUME_NORM is 65536.
+    volumes=()
+    for raw in "${channel_volumes[@]}"; do
+      volumes+=("$(((raw * target + peak / 2) / peak))")
+    done
+  fi
+
+  pactl set-sink-volume "$sink" "${volumes[@]}" || exit 1
+  pactl set-sink-mute "$sink" 0 || exit 1
   percent=$next
   if ((percent == 0)); then
     icon="volume-muted"
diff --git a/test/shell.d/audio-pactl-test.sh b/test/shell.d/audio-pactl-test.sh
index c08b9ab6f94b..c7ecaeb3e89b 100644
--- a/test/shell.d/audio-pactl-test.sh
+++ b/test/shell.d/audio-pactl-test.sh
@@ -88,7 +88,7 @@ OUT
     echo "alsa_output.speakers"
     ;;
   "get-sink-volume "*)
-    echo "Volume: front-left: 32768 /  50% / -18.06 dB"
+    echo "${SINK_VOLUME:-Volume: front-left: 32768 /  50% / -18.06 dB}"
     ;;
   "get-sink-mute "*)
     echo "Mute: no"
@@ -148,6 +148,23 @@ grep -qx 'C pactl get-sink-mute alsa_output.speakers' "$CALLS" ||
   fail 'audio-output-volume reads sink mute in the C locale' "$(calls)"
 pass 'audio-output-volume reads pactl outputs in the C locale'
 
+: >"$CALLS"
+SINK_VOLUME='Volume: front-left: 32768 /  50% / -18.06 dB,   front-right: 52428 /  80% / -5.81 dB' \
+  omarchy-audio-output-volume lower
+grep -q 'pactl set-sink-volume alsa_output.speakers 30720 49152$' "$CALLS" ||
+  fail 'audio-output-volume scales both channels from the louder one' "$(calls)"
+grep -qx 'omarchy-osd -i volume-high -p 75' "$CALLS" ||
+  fail 'audio-output-volume shows the new peak volume' "$(calls)"
+pass 'audio-output-volume preserves stereo balance'
+
+# pactl rejects 32 separate values, so a 32-channel sink gets one level for all.
+: >"$CALLS"
+many_channels=$(printf ', aux%s: 32768 /  50%% / -18.06 dB' {1..31})
+SINK_VOLUME="Volume: aux0: 65536 / 100% / 0.00 dB$many_channels" omarchy-audio-output-volume -50
+grep -q 'pactl set-sink-volume alsa_output.speakers 50%$' "$CALLS" ||
+  fail 'audio-output-volume sets one level on a 32-channel sink' "$(calls)"
+pass 'audio-output-volume still adjusts a 32-channel sink'
+
 : >"$CALLS"
 (
   eval "$(sed -n '/^app_streams() {/,/^}/p' "$ROOT/bin/omarchy-audio-tuning")"
UPSTREAM_PATCH
