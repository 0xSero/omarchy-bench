import QtQuick
import Quickshell
import Quickshell.Io
import "battery" as Battery

ShellRoot {
  Battery.Service { id: service }
  FileView {
    id: disk
    path: service.stateDir + "/usage.json"
    blockLoading: true
    printErrors: false
  }
  Timer {
    interval: 100; running: true; repeat: true
    property int step: 0
    onTriggered: {
      if (++step > 50) { console.log("TIMEOUT"); Qt.quit(); return }
      disk.reload()
      var history = JSON.parse(disk.text() || "{}")
      var keys = Object.keys(history)
      if (!keys.length) return
      var reading = history[keys[keys.length-1]]
      if (reading.level === 67 && !change.sent) {
        change.sent = true
        change.running = true
      } else if (reading.level === 65) {
        console.log("MEASURED " + JSON.stringify([reading.level,reading.used]))
        Qt.quit()
      }
    }
  }
  Process {
    id: change
    property bool sent: false
    command: ["gdbus","call","--system","--dest","org.freedesktop.UPower",
              "--object-path","/org/freedesktop/UPower/devices/DisplayDevice",
              "--method","org.example.Trace.SetPercentage","65.0"]
  }
}
