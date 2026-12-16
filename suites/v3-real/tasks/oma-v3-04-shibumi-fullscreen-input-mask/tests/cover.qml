import QtQuick
import "../hancore.shibumi.bar/core/FullscreenInput.js" as Input

Item {
  property var monitor: ({x: -1600, y: 120, width: 1600, height: 900})
  property var workspaceId: 7
  property bool hasFullscreen: true
  property string special: ""
  property var windows: []
  readonly property bool covered: Input.fullscreenOn(windows, workspaceId, hasFullscreen, special, monitor)
  function window(id, name, flags, x, y, w, h) {
    return {workspace: {id: id, name: name}, lastIpcObject: {fullscreen: flags, at: [x,y], size: [w,h]}}
  }
  function check(condition, message) { if (!condition) throw Error(message) }
  Component.onCompleted: Qt.callLater(function() {
    try {
      const mode = Qt.application.arguments.slice(-1)[0]
      const signed = window(7, "7", 2, -1600, 120, 1600, 900)
      if (mode === "monitors") {
        windows = [window(7, "7", 2, 0, 0, 1920, 1080), signed]
        check(covered, "left display did not yield")
        windows = windows.slice(0, 1)
        check(!covered, "right display took input from left")
        monitor = {x: 0, y: 0, width: 1920, height: 1080}
        check(covered, "right display did not yield")
      } else if (mode === "rounding") {
        windows = [window(7, "7", 3, -1599, 121, 1598, 898)]
        check(covered, "fractional scale tolerance")
        windows = [window(7, "7", 2, -1598, 120, 1598, 900)]
        check(!covered, "partly exposed edge")
      } else if (mode === "workspace") {
        windows = [signed, window(8, "8", 1, -1600, 120, 1600, 900)]
        check(covered, "fullscreen")
        workspaceId = 8
        check(!covered, "maximized workspace")
        workspaceId = 7
        check(covered, "switch back")
        hasFullscreen = false
        check(!covered, "cached window after toggle")
      } else if (mode === "special") {
        windows = [signed]
        special = "special:notes"
        check(!covered, "normal window behind special")
        hasFullscreen = false
        windows = [signed, window(-99, "special:notes", 2, -1600, 120, 1600, 900)]
        check(covered, "fullscreen on active special workspace")
      } else throw Error("unknown case")
      console.log("coverage passed " + mode)
      Qt.exit(0)
    } catch (e) { console.error(e); Qt.exit(1) }
  })
}
