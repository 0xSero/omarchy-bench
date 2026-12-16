import QtQuick
QtObject {
    required property var tokens
    readonly property color surface: tokens.surface
    readonly property color selection: tokens.selection
}
