#!/bin/bash
set -euo pipefail
cd /home/omarchy/checkout
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/bin/omarchy-weather-location b/bin/omarchy-weather-location
index 08b05a13d47c..9c90242334a3 100755
--- a/bin/omarchy-weather-location
+++ b/bin/omarchy-weather-location
@@ -3,18 +3,23 @@
 # omarchy:summary=Show or set the location used for weather reports
 #
 # State lives in ~/.local/state/omarchy/settings/weather.json as
-# {"name": ..., "latitude": ..., "longitude": ...}. A missing file means the
-# location is auto-detected by geo.omarchy.org, which answers in this shape.
-# Coordinates make the weather panel exact; a hand-written {"name": "Malibu"}
-# alone works too.
+# {"name": ..., "latitude": ..., "longitude": ..., "country": ...}. A missing
+# file means the location is auto-detected by geo.omarchy.org, which answers in
+# this shape. Coordinates make the weather panel exact; a hand-written
+# {"name": "Malibu"} alone works too. A two-letter ISO 3166-1 country code is
+# what the panel picks metric or imperial units from, so a pinned place keeps
+# its own units when wttr.in cannot be reached.
 #
 #   (no args)           the current location: the stored name, or the
 #                       IP-detected city when nothing is set
-#   --set <name> [lat,lon]  store a location
+#   --set <name> [lat,lon] [--country <code>]
+#                       store a location
 #   --clear             return to IP auto-detect
 
 LOC_FILE="$HOME/.local/state/omarchy/settings/weather.json"
 COORDS_PATTERN='^(-?[0-9]+(\.[0-9]+)?),(-?[0-9]+(\.[0-9]+)?)$'
+COUNTRY_PATTERN='^[A-Z]{2}$'
+USAGE="Usage: omarchy-weather-location [--set <name> [lat,lon] [--country <code>]|--clear]"
 
 case "${1:-}" in
 "")
@@ -26,14 +31,41 @@ case "${1:-}" in
   [[ -n $name ]] && echo "$name"
   ;;
 --set)
-  [[ -n ${2:-} ]] || { echo "Usage: omarchy-weather-location --set <name> [lat,lon]" >&2; exit 1; }
-  if [[ -n ${3:-} ]]; then
-    [[ ${3} =~ $COORDS_PATTERN ]] || { echo "Invalid coordinates: $3 (expected lat,lon)" >&2; exit 1; }
-    location=$(jq -en --arg name "$2" --argjson latitude "${3%,*}" --argjson longitude "${3#*,}" \
-      '{$name, $latitude, $longitude} | select(-90 <= .latitude and .latitude <= 90 and -180 <= .longitude and .longitude <= 180)') ||
-      { echo "Invalid coordinates: $3 (latitude -90 to 90, longitude -180 to 180)" >&2; exit 1; }
+  [[ -n ${2:-} && ${2} != --* ]] || { echo "$USAGE" >&2; exit 1; }
+  name=$2
+  shift 2
+  coords=""
+  country=""
+  while (( $# > 0 )); do
+    case "$1" in
+      --country)
+        [[ -n ${2:-} ]] || { echo "$USAGE" >&2; exit 1; }
+        country=${2^^}
+        [[ $country =~ $COUNTRY_PATTERN ]] || { echo "Invalid country: $2 (expected a two-letter ISO 3166-1 code)" >&2; exit 1; }
+        shift 2
+        ;;
+      --*)
+        echo "$USAGE" >&2
+        exit 1
+        ;;
+      *)
+        if [[ -z $coords ]]; then
+          coords=$1
+        else
+          echo "$USAGE" >&2
+          exit 1
+        fi
+        shift
+        ;;
+    esac
+  done
+  if [[ -n $coords ]]; then
+    [[ $coords =~ $COORDS_PATTERN ]] || { echo "Invalid coordinates: $coords (expected lat,lon)" >&2; exit 1; }
+    location=$(jq -en --arg name "$name" --arg country "$country" --argjson latitude "${coords%,*}" --argjson longitude "${coords#*,}" \
+      '{$name, $latitude, $longitude} + (if $country == "" then {} else {$country} end) | select(-90 <= .latitude and .latitude <= 90 and -180 <= .longitude and .longitude <= 180)') ||
+      { echo "Invalid coordinates: $coords (latitude -90 to 90, longitude -180 to 180)" >&2; exit 1; }
   else
-    location=$(jq -n --arg name "$2" '{$name}') || exit 1
+    location=$(jq -n --arg name "$name" --arg country "$country" '{$name} + (if $country == "" then {} else {$country} end)') || exit 1
   fi
   mkdir -p "$(dirname "$LOC_FILE")"
   echo "$location" >"$LOC_FILE"
@@ -42,7 +74,7 @@ case "${1:-}" in
   rm -f "$LOC_FILE"
   ;;
 *)
-  echo "Usage: omarchy-weather-location [--set <name> [lat,lon]|--clear]" >&2
+  echo "$USAGE" >&2
   exit 1
   ;;
 esac
diff --git a/manual/10-notices.md b/manual/10-notices.md
index e0dea03d2adb..9a9a180685a6 100644
--- a/manual/10-notices.md
+++ b/manual/10-notices.md
@@ -28,6 +28,8 @@ Silencing notifications holds them back, except Omarchy's own confirmations, eme
 
 The location is detected from your IP address, which is usually close enough, but not always. You can pin it down with `omarchy weather location --set Malibu`, or be exact about it by adding coordinates: `omarchy weather location --set Malibu 34.0259,-118.7798`. Run `omarchy weather location` on its own to see where it thinks you are, and `--clear` to go back to auto-detection.
 
+Units follow the pinned place's country when one is saved, and picking a search suggestion saves its country for you. From the CLI, pass a two-letter code: `omarchy weather location --set Melbourne -37.8136,144.9631 --country AU` keeps Melbourne in °C on an `en_US` session even when wttr.in is unavailable. Without a saved country, units follow wttr.in's reported country, then the session's locale.
+
 ### Battery
 
 `Super + Ctrl + Alt + B`
diff --git a/shell/plugins/panels/weather/Model.js b/shell/plugins/panels/weather/Model.js
index 1dab36206d13..0169e1cc9614 100644
--- a/shell/plugins/panels/weather/Model.js
+++ b/shell/plugins/panels/weather/Model.js
@@ -1,8 +1,17 @@
-// weather.json holds {"name": ..., "latitude": ..., "longitude": ...} (see
+// An ISO 3166-1 alpha-2 code, upper-cased. Anything else, a country name
+// included, means unknown: it cannot be answered from a place we only have a
+// name for.
+function countryCode(value) {
+  var code = String(value || "").replace(/^\s+|\s+$/g, "").toUpperCase()
+  return /^[A-Z]{2}$/.test(code) ? code : ""
+}
+
+// weather.json holds
+// {"name": ..., "latitude": ..., "longitude": ..., "country": ...} (see
 // omarchy-weather-location, which owns the format). Missing, blank, or
 // unparseable means the location is auto-detected (see isAutoLocation).
 function parseLocationFile(raw) {
-  var unset = { name: "", latitude: null, longitude: null }
+  var unset = { name: "", latitude: null, longitude: null, country: "" }
   try {
     var data = JSON.parse(String(raw || ""))
     if (!data || typeof data !== "object") return unset
@@ -13,7 +22,8 @@ function parseLocationFile(raw) {
     return {
       name: typeof data.name === "string" ? data.name.replace(/^\s+|\s+$/g, "") : "",
       latitude: hasCoordinates ? latitude : null,
-      longitude: hasCoordinates ? longitude : null
+      longitude: hasCoordinates ? longitude : null,
+      country: countryCode(data.country)
     }
   } catch (e) {
     return unset
@@ -62,7 +72,8 @@ function parseGeocodingResults(raw) {
         name: String(r.name),
         description: region,
         latitude: r.latitude,
-        longitude: r.longitude
+        longitude: r.longitude,
+        country: countryCode(r.country_code)
       })
     }
     return out
@@ -73,14 +84,14 @@ function parseGeocodingResults(raw) {
 
 function locationCommit(text, suggestions, selectedIndex) {
   var name = String(text || "").replace(/^\s+|\s+$/g, "")
-  if (name === "") return { name: "", latitude: null, longitude: null }
+  if (name === "") return { name: "", latitude: null, longitude: null, country: "" }
 
   var choices = suggestions || []
   var index = Math.max(0, Math.min(parseInt(selectedIndex, 10) || 0, choices.length - 1))
   var suggestion = choices[index]
   if (suggestion) return suggestion
 
-  return { name: name, latitude: null, longitude: null }
+  return { name: name, latitude: null, longitude: null, country: "" }
 }
 
 function isFutureForecastDate(dateString, todayString) {
@@ -117,7 +128,7 @@ function normalizedUnit(value) {
 
 function localeUsesImperial(localeName) {
   var name = String(localeName || "").replace(".", "_")
-  return /^en[_-]US($|[_.-])/.test(name) || /^en[_-]LR($|[_.-])/.test(name) || /^my($|[_.-])/.test(name)
+  return /^[a-z]{2,3}[_-](US|LR|MM)($|[_.-])/i.test(name) || /^my($|[_.-])/i.test(name)
 }
 
 function countryUsesImperial(countryName) {
@@ -127,10 +138,14 @@ function countryUsesImperial(countryName) {
     .toLowerCase()
   if (!country) return null
   if (country === "us" || country === "usa" || country === "united states" || country === "united states of america") return true
-  if (country === "liberia" || country === "myanmar" || country === "burma") return true
+  if (country === "liberia" || country === "lr" || country === "myanmar" || country === "mm" || country === "burma") return true
   return false
 }
 
+function measurementLocale(lcAll, lcMeasurement, fallbackLocale) {
+  return String(lcAll || lcMeasurement || fallbackLocale || "").replace(/^\s+|\s+$/g, "")
+}
+
 function shouldUseImperial(unitOverride, localeName, countryName) {
   var unit = normalizedUnit(unitOverride)
   if (unit === "imperial") return true
@@ -300,6 +315,7 @@ if (typeof module !== "undefined") {
     normalizedUnit: normalizedUnit,
     localeUsesImperial: localeUsesImperial,
     countryUsesImperial: countryUsesImperial,
+    measurementLocale: measurementLocale,
     shouldUseImperial: shouldUseImperial,
     dayName: dayName,
     openMeteoForecastDays: openMeteoForecastDays,
diff --git a/shell/plugins/panels/weather/Panel.qml b/shell/plugins/panels/weather/Panel.qml
index af27d47c9b44..f613e058f0de 100644
--- a/shell/plugins/panels/weather/Panel.qml
+++ b/shell/plugins/panels/weather/Panel.qml
@@ -61,16 +61,18 @@ Panel {
 
   // Parsed wttr.in j1 response. Kept on failure so stale data stays visible.
   property var report: null
+  property string reportQuery: ""
+  property string forecastRequestQuery: ""
   property var dailyForecastReport: null
 
   // Configured location, read from the weather.json state file (owned by
   // omarchy-weather-location). The watch makes hand edits take effect live.
-  property var configuredLocationState: ({ name: "", latitude: null, longitude: null })
+  property var configuredLocationState: ({ name: "", latitude: null, longitude: null, country: "" })
   readonly property string configuredLocation: configuredLocationState.name
 
   // With nothing configured, where geo.omarchy.org places this network, in the
   // same shape. Kept when a later lookup fails.
-  property var detectedLocationState: ({ name: "", latitude: null, longitude: null })
+  property var detectedLocationState: ({ name: "", latitude: null, longitude: null, country: "" })
   property bool detectingLocation: false
   readonly property bool autoLocation: Model.isAutoLocation(configuredLocationState)
   onAutoLocationChanged: if (autoLocation) detectLocation()
@@ -133,11 +135,17 @@ Panel {
   readonly property bool hasCoordinates: !isNaN(parseFloat(String(locationState.latitude))) && !isNaN(parseFloat(String(locationState.longitude)))
   readonly property var openMeteoCurrent: Model.openMeteoCurrentCondition(dailyForecastReport)
   readonly property var current: (hasCoordinates && openMeteoCurrent) ? openMeteoCurrent : ((report && report.current_condition && report.current_condition[0]) ? report.current_condition[0] : openMeteoCurrent)
-  readonly property var areaInfo: report && report.nearest_area && report.nearest_area[0] ? report.nearest_area[0] : null
+  readonly property var areaInfo: (report && reportQuery === locationQuery && report.nearest_area && report.nearest_area[0]) ? report.nearest_area[0] : null
   readonly property var forecastDays: buildForecastDays()
   readonly property string reportCountry: areaInfo && areaInfo.country && areaInfo.country[0] ? areaInfo.country[0].value : ""
 
-  readonly property bool useImperial: Model.shouldUseImperial(setting("unit", ""), Qt.locale().name, reportCountry)
+  // The country the units follow: the pinned place's own, which weather.json
+  // and geo.omarchy.org both carry, so a wttr.in failure cannot flip a foreign
+  // location to US units. wttr.in's report answers next, then the locale.
+  readonly property string unitCountry: String(locationState.country || "") || reportCountry
+  readonly property string unitLocale: Model.measurementLocale(Quickshell.env("LC_ALL"), Quickshell.env("LC_MEASUREMENT"), Quickshell.env("LANG") || Qt.locale().name)
+
+  readonly property bool useImperial: Model.shouldUseImperial(setting("unit", ""), unitLocale, unitCountry)
 
   // Auto-refresh interval in minutes; clamped to a sane minimum.
   readonly property int refreshMinutes: Math.max(1, parseInt(setting("refreshMinutes", 15), 10) || 15)
@@ -165,7 +173,7 @@ Panel {
     // rather than have wttr.in look this machine up. Its answer, or its
     // failure, refreshes again.
     if (detectingLocation && locationQuery === "") return
-    if (!forecastProc.running) forecastProc.running = true
+    startForecast()
     // With coordinates this fetches open-meteo right away — no need to wait
     // for the slow wttr response. Without them it's a no-op until wttr
     // reports the area.
@@ -247,9 +255,10 @@ Panel {
     configuredLocationState = {
       name: location.name,
       latitude: location.latitude,
-      longitude: location.longitude
+      longitude: location.longitude,
+      country: location.country || ""
     }
-    persistLocation(location.name, location.latitude, location.longitude)
+    persistLocation(location.name, location.latitude, location.longitude, location.country)
   }
 
   function clearLocation() {
@@ -264,22 +273,29 @@ Panel {
     configuredLocationState = {
       name: suggestion.name,
       latitude: suggestion.latitude,
-      longitude: suggestion.longitude
+      longitude: suggestion.longitude,
+      country: suggestion.country || ""
     }
-    persistLocation(suggestion.name, suggestion.latitude, suggestion.longitude)
+    persistLocation(suggestion.name, suggestion.latitude, suggestion.longitude, suggestion.country)
   }
 
   function finishSavingLocation() {
     if (savingLocation && savingLocationQueryStarted) cancelEditingLocation()
   }
 
-  function persistLocation(name, latitude, longitude) {
+  // The country rides along so the panel can pick units from the place itself
+  // rather than whichever provider happens to answer first.
+  function persistLocation(name, latitude, longitude, country) {
+    var args = ["omarchy-weather-location"]
     if (name && latitude !== null && longitude !== null)
-      locationSaveProc.command = ["omarchy-weather-location", "--set", name, latitude + "," + longitude]
+      args = args.concat(["--set", name, latitude + "," + longitude])
     else if (name)
-      locationSaveProc.command = ["omarchy-weather-location", "--set", name]
+      args = args.concat(["--set", name])
     else
-      locationSaveProc.command = ["omarchy-weather-location", "--clear"]
+      args.push("--clear")
+    if (name && country) args = args.concat(["--country", country])
+
+    locationSaveProc.command = args
     locationSaveProc.running = true
   }
 
@@ -355,12 +371,22 @@ Panel {
     return Model.iconForCode(code, night)
   }
 
+  function startForecast() {
+    if (forecastProc.running) return
+    forecastRequestQuery = locationQuery
+    forecastProc.running = true
+  }
+
   Process {
     id: forecastProc
-    command: ["curl", "-fsS", "--max-time", "10", "https://wttr.in/" + root.locationQuery + "?format=j1"]
+    command: ["curl", "-fsS", "--max-time", "10", "https://wttr.in/" + root.forecastRequestQuery + "?format=j1"]
     stdout: StdioCollector {
       waitForEnd: true
       onStreamFinished: {
+        if (root.forecastRequestQuery !== root.locationQuery) {
+          Qt.callLater(root.startForecast)
+          return
+        }
         var raw = String(text || "").trim()
         if (!raw) {
           root.scheduleForecastRetry()
@@ -369,6 +395,7 @@ Panel {
         try {
           var parsed = JSON.parse(raw)
           root.report = parsed
+          root.reportQuery = root.forecastRequestQuery
           if (!root.hasConfiguredCoordinates)
             root.label = Model.provisionalCurrentIcon(parsed.current_condition && parsed.current_condition[0], root.label)
           root.forecastRetries = 0
@@ -398,7 +425,7 @@ Panel {
   Timer {
     id: forecastRetryTimer
     interval: 2500
-    onTriggered: if (!forecastProc.running) forecastProc.running = true
+    onTriggered: root.startForecast()
   }
 
   // With configured coordinates this fetch is the only thing that updates the
diff --git a/test/shell.d/weather-unit-test.sh b/test/shell.d/weather-unit-test.sh
new file mode 100755
index 000000000000..aa6ff1bdd4c6
--- /dev/null
+++ b/test/shell.d/weather-unit-test.sh
@@ -0,0 +1,118 @@
+#!/bin/bash
+
+set -euo pipefail
+
+source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"
+
+run_node_test <<'JS'
+const weather = requireFromRoot('shell/plugins/panels/weather/Model.js')
+
+// 1. geo.omarchy.org auto-detect keeps country code; missing/invalid values drop cleanly.
+const detectedNL = weather.parseLocationFile(JSON.stringify({
+  name: 'Heemserveen', latitude: 52.58167, longitude: 6.56667, country: 'NL', timezone: 'Europe/Amsterdam'
+}))
+assertDeepEqual(
+  detectedNL,
+  { name: 'Heemserveen', latitude: 52.58167, longitude: 6.56667, country: 'NL' },
+  'weather keeps geo.omarchy.org country code'
+)
+assertEqual(weather.parseLocationFile('{"name":"Malibu","latitude":34.02577,"longitude":-118.7804,"country":"us"}').country, 'US', 'weather upper-cases stored ISO country codes')
+assertEqual(weather.parseLocationFile('{"name":"Malibu","country":"United States"}').country, '', 'weather ignores non-ISO country strings in weather.json')
+assertEqual(weather.parseLocationFile('{"name":"Amsterdam"}').country, '', 'weather reads missing country as empty')
+assertEqual(weather.parseLocationFile('').country, '', 'weather reads missing location file as empty country')
+
+// 2. Open-Meteo geocoding keeps country_code for pinned places.
+assertDeepEqual(
+  weather.parseGeocodingResults(JSON.stringify({
+    results: [
+      { name: 'Amsterdam', latitude: 52.37403, longitude: 4.88969, admin1: 'North Holland', country: 'Netherlands', country_code: 'nl' },
+      { name: 'Malibu', latitude: 34.02577, longitude: -118.7804, admin1: 'California', country: 'United States', country_code: 'US' },
+      { name: 'Bare', latitude: 2.0, longitude: 3.0 }
+    ]
+  })),
+  [
+    { name: 'Amsterdam', description: 'North Holland, Netherlands', latitude: 52.37403, longitude: 4.88969, country: 'NL' },
+    { name: 'Malibu', description: 'California, United States', latitude: 34.02577, longitude: -118.7804, country: 'US' },
+    { name: 'Bare', description: '', latitude: 2.0, longitude: 3.0, country: '' }
+  ],
+  'weather preserves ISO country_code from Open-Meteo geocoding results'
+)
+assertDeepEqual(
+  weather.locationCommit('ams', [{ name: 'Amsterdam', latitude: 52.37403, longitude: 4.88969, country: 'NL' }], 0),
+  { name: 'Amsterdam', latitude: 52.37403, longitude: 4.88969, country: 'NL' },
+  'weather preserves country when committing a geocoding suggestion'
+)
+assertDeepEqual(
+  weather.locationCommit('  Amsterdam  ', [], 0),
+  { name: 'Amsterdam', latitude: null, longitude: null, country: '' },
+  'weather commits bare typed location with empty country'
+)
+
+// 3. Broken-path unit matrix: wttr.in down/500 while geo.omarchy.org or Open-Meteo answers.
+assertEqual(weather.shouldUseImperial('', 'en_US', detectedNL.country), false, 'auto-detected NL stays metric on en_US when wttr.in is down')
+assertEqual(weather.shouldUseImperial('', 'en_US', 'AU'), false, 'pinned AU stays metric on en_US when wttr.in is down')
+assertEqual(weather.shouldUseImperial('', 'nl_NL', 'US'), true, 'pinned US stays imperial on nl_NL when wttr.in is down')
+assertEqual(weather.shouldUseImperial('', 'en_GB', 'LR'), true, 'Liberia ISO code LR reads imperial')
+assertEqual(weather.shouldUseImperial('', 'en_GB', 'MM'), true, 'Myanmar ISO code MM reads imperial')
+
+// 4. Country unknown (geo.omarchy.org and wttr.in both down, or legacy weather.json):
+//    POSIX locale precedence (LC_ALL > LC_MEASUREMENT > fallback LANG).
+assertEqual(weather.measurementLocale('', 'nl_NL.UTF-8', 'en_US'), 'nl_NL.UTF-8', 'weather prefers LC_MEASUREMENT over LANG')
+assertEqual(weather.measurementLocale('en_US.UTF-8', 'nl_NL.UTF-8', 'en_GB'), 'en_US.UTF-8', 'weather lets LC_ALL override LC_MEASUREMENT')
+assertEqual(weather.measurementLocale('', '', 'en_US'), 'en_US', 'weather falls back to system locale when LC_ALL and LC_MEASUREMENT are unset')
+assertEqual(
+  weather.shouldUseImperial('', weather.measurementLocale('', 'nl_NL.UTF-8', 'en_US'), ''),
+  false,
+  'legacy location without country stays metric under LC_MEASUREMENT=nl_NL.UTF-8 when wttr.in is down'
+)
+assertEqual(
+  weather.shouldUseImperial('', weather.measurementLocale('en_US.UTF-8', 'nl_NL.UTF-8', 'nl_NL'), ''),
+  true,
+  'LC_ALL=en_US.UTF-8 overrides LC_MEASUREMENT when no country is known'
+)
+
+// 5. Fallback to wttr.in full country name when geo.omarchy.org failed, and explicit user overrides.
+assertEqual(weather.shouldUseImperial('', 'en_US', 'Netherlands'), false, 'wttr.in full country name overrides en_US when geo.omarchy.org failed')
+assertEqual(weather.shouldUseImperial('', 'nl_NL', 'United States of America'), true, 'wttr.in US country name overrides nl_NL')
+assertEqual(weather.shouldUseImperial('metric', 'en_US', 'US'), false, 'explicit metric unit overrides country and locale')
+assertEqual(weather.shouldUseImperial('imperial', 'nl_NL', 'NL'), true, 'explicit imperial unit overrides country and locale')
+assertEqual(weather.shouldUseImperial('', 'es_US.UTF-8', ''), true, 'non-English US territory locale reads imperial when no country is known')
+JS
+
+# 6. CLI contract for omarchy-weather-location (--country optional, validated, backward compatible).
+test_tmp=$(mktemp -d)
+trap 'rm -rf "$test_tmp"' EXIT
+
+weather_location() {
+  HOME="$test_tmp" "$ROOT/bin/omarchy-weather-location" "$@"
+}
+
+weather_location --set "Sydney" "-33.8688,151.2093" --country au
+actual=$(jq -c . "$test_tmp/.local/state/omarchy/settings/weather.json")
+[[ $actual == '{"name":"Sydney","latitude":-33.8688,"longitude":151.2093,"country":"AU"}' ]] || fail "weather location stores upper-cased country code with coordinates" "$actual"
+pass "weather location stores upper-cased country code with coordinates"
+
+weather_location --set "Malibu" "34.02577,-118.7804"
+actual=$(jq -c . "$test_tmp/.local/state/omarchy/settings/weather.json")
+[[ $actual == '{"name":"Malibu","latitude":34.02577,"longitude":-118.7804}' ]] || fail "weather location keeps backward-compatible JSON without --country" "$actual"
+pass "weather location keeps backward-compatible JSON without --country"
+
+weather_location --set "Amsterdam" --country nl
+actual=$(jq -c . "$test_tmp/.local/state/omarchy/settings/weather.json")
+[[ $actual == '{"name":"Amsterdam","country":"NL"}' ]] || fail "weather location stores country code for bare name" "$actual"
+pass "weather location stores country code for bare name"
+
+if weather_location --set "Sydney" "-33.8688,151.2093" --country Australia 2>/dev/null; then
+  fail "weather location rejects non-ISO country name"
+fi
+pass "weather location rejects non-ISO country name"
+
+if weather_location --set "Sydney" "-33.8688,151.2093" --unknown foo 2>/dev/null; then
+  fail "weather location rejects unknown flags"
+fi
+pass "weather location rejects unknown flags"
+
+if weather_location --set "" "34.02577,-118.7804" 2>/dev/null; then
+  fail "weather location rejects an empty name even when coordinates follow"
+fi
+pass "weather location rejects an empty name even when coordinates follow"
UPSTREAM_PATCH
