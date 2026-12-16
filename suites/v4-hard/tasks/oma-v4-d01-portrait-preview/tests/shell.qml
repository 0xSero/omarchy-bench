import QtQuick
import Quickshell
Scope {
    id: harness
    property int transformCode: 5
    property var workspaces: [{
        id: 2, toplevels: {values: []},
        monitor: {x: -125, y: 80, width: 2400, height: 1500, scale: 1.25,
                  lastIpcObject: {transform: transformCode, reserved: [12, 24, 8, 16]}}
    }]
    Spaces { id: widget; previewWorkspaceId: 2; settings: ({perMonitor: false, previewSize: "small"}) }
    Timer {
        interval: 180; repeat: true; running: true
        onTriggered: {
            try {
                let area = widget.workspaceMap[2].area
                let portrait = harness.transformCode % 2 === 1
                let w = (portrait ? 1200 : 1920) - 20, h = (portrait ? 1920 : 1200) - 40
                if (area.x !== -113 || area.y !== 104 || area.width !== w || area.height !== h)
                    throw Error("wrong logical workspace " + JSON.stringify(area))
                let card = Array.from(widget.resources).find(x => x.triggerMode === "hover" && x.mapWidth !== undefined)
                if (!card || !(card.mapWidth > 0) || !(card.mapHeight > 0) ||
                    Math.abs(card.mapWidth / card.mapHeight - w / h) > 0.001)
                    throw Error("popup does not preserve the usable aspect")
                if (portrait) {
                    harness.longSide = card.mapHeight
                    harness.transformCode = 2
                } else {
                    if (Math.abs(card.mapWidth - harness.longSide) > 1)
                        throw Error("preset extent changed with orientation")
                    console.log("BENCH_PASS rotated and landscape workspace popup")
                    Qt.quit()
                }
            } catch (e) { console.error(e); Qt.exit(1) }
        }
    }
    property real longSide: 0
}
