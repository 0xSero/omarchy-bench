import QtQuick
import Quickshell
import Quickshell.Io
import "weather" as Weather

ShellRoot {
  Item { Weather.Panel { id: panel } }
  Timer {
    running: true
    interval: 200
    onTriggered: {
      // A late US report is still displayed when the user types a new place.
      panel.configuredLocationState = {name: "Berlin", latitude: null, longitude: null}
      panel.report = {nearest_area: [{country: [{value: "United States"}]}]}
      if (panel.tempUnit !== "°C") { console.log("CASE_FAILED stale report", panel.tempUnit); Qt.quit(); return }
      panel.pickSuggestion({name: "Seattle", latitude: 47, longitude: -122, country: "US"})
      if (panel.tempUnit !== "°F") { console.log("CASE_FAILED suggestion", panel.tempUnit); Qt.quit(); return }
      panel.settings = {unit: "metric"}
      if (panel.tempUnit !== "°C") { console.log("CASE_FAILED override", panel.tempUnit); Qt.quit(); return }
      finish.start()
    }
  }
  FileView {
    id: saved
    path: Quickshell.env("HOME") + "/.local/state/omarchy/settings/weather.json"
    watchChanges: true
    onFileChanged: reload()
  }
  Timer {
    id: finish
    interval: 50
    repeat: true
    onTriggered: {
      var text = saved.text()
      if (!text) return
      var location = JSON.parse(text)
      if (location.name === "Seattle" && location.country === "US") {
        console.log("PANEL_CASES_PASSED")
        Qt.quit()
      }
    }
  }
}
