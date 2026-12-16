import QtQuick
import Quickshell
import "power" as Power

ShellRoot {
  PanelWindow {
    anchors { top: true; left: true; right: true }
    implicitHeight: 32
    Power.Panel {
      id: panel
      bar: QtObject {
        property color foreground: "white"
        property color barForeground: "white"
        property string fontFamily: "sans-serif"
        property bool vertical: false
        property var shell: null
      }
    }
  }
  function pairs(item, rows) {
    if (!item) return
    if (typeof item.label === "string" && typeof item.value === "string")
      rows[item.label] = item.value
    for (var child of item.children || []) pairs(child, rows)
  }
  Timer {
    interval: 100; running: true; repeat: true
    property int step: 0
    onTriggered: {
      if (++step > 55) { console.log("TIMEOUT " + JSON.stringify(panel.batteryInfo)); Qt.quit(); return }
      if (!panel.batteryPresent) return
      if (!panel.opened) { panel.open(); return }
      if (!panel.batteryInfo.sleep_duration) { panel.refreshBatteryInfo(); return }
      var rows = {}
      for (var child of panel.data) if (child.loadedContent) pairs(child.loadedContent, rows)
      if (!Object.keys(rows).length) return
      console.log("MEASURED " + JSON.stringify(rows))
      Qt.quit()
    }
  }
}
