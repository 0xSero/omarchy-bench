import QtQuick
import Quickshell
import Quickshell.Io
import "battery" as Battery
import "clock" as Clock

ShellRoot {
  Battery.Service { id: service }
  FileView {
    id: disk
    path: service.stateDir + "/usage.json"
    blockLoading: true
    printErrors: false
  }
  Process { id: change }
  Timer {
    interval: 150; running: true; repeat: true
    property int step: 0
    property int attempts: 0
    property var samples: []
    function advance(seconds, percent) {
      Clock.WallTime.seconds = seconds
      change.command = ["gdbus","call","--system","--dest","org.freedesktop.UPower",
                        "--object-path","/org/freedesktop/UPower/devices/DisplayDevice",
                        "--method","org.example.Trace.SetPercentage",String(percent)]
      change.running = true
    }
    onTriggered: {
      if (++attempts > 45) { console.log("TIMEOUT " + JSON.stringify(samples)); Qt.quit(); return }
      if (attempts % 2 === 1) { disk.reload(); return }
      var saved = JSON.parse(disk.text() || "{}")["36000"]
      if (!saved || !service.usageHeld || change.running) return
      if (step === 0 && saved.level === 67) {
        samples.push(saved.level); advance(36060, 66.6)
      } else if (step === 1 && service.usageHeld.level === 66.6) {
        samples.push(saved.level); advance(36100, 65.8)
      } else if (step === 2 && service.usageHeld.level === 65.8 && saved.level === 65.8) {
        samples.push(saved.level); advance(36399, 65.6)
      } else if (step === 3 && service.usageHeld.level === 65.6) {
        samples.push(saved.level)
        Clock.WallTime.seconds = 36400
        service.recordUsage(false)
      } else if (step === 4 && saved.level === 65.6) {
        samples.push(saved.level)
        console.log("MEASURED " + JSON.stringify(samples)); Qt.quit()
      } else return
      step++
    }
  }
}
