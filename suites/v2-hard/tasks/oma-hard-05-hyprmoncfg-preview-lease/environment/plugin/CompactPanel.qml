import QtQuick
Item {
    property int availableHeight: 600
    property int rowCount: 0
    readonly property int footerHeight: 44
    readonly property int bodyHeight: Math.min(rowCount * 32, height)
    height: Math.min(availableHeight, bodyHeight + footerHeight)
}
