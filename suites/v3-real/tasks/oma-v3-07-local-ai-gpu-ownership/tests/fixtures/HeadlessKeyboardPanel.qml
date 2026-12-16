import QtQuick
Item { property var anchorItem; property var owner; property var bar; property bool open; property var focusTarget; property int padding
property var screen: null; property int contentWidth; property int contentHeight; width:contentWidth; height:contentHeight
function fittedContentWidth(w){return w} function fittedContentHeight(h){return h} }
