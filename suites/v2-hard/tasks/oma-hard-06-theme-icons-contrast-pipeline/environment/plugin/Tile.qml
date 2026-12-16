import QtQuick
import "." as Theme
Rectangle {
    property var tokens: ({surface:"#ffffff", selection:"#000000"})
    property bool activeRow: false
    property color readableInk: "#000000"
    readonly property color labelColor: readableInk
    Theme.BridgeColor { id: bridge; tokens: parent.tokens }
    color: activeRow ? Color.selection : Color.surface
}
