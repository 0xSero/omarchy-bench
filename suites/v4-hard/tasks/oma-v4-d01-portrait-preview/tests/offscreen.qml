import QtQuick
import "Model.js" as Model
Item {
    Component.onCompleted: Qt.callLater(function() {
        try {
            let native = Model.monitorArea({x: -400, y: 80, width: 900, height: 1600, scale: 1.25, reserved: [12, 8, 24, 4], transform: 0})
            let rotated = Model.monitorArea({x: -400, y: 80, width: 1600, height: 900, scale: 1.25, reserved: [12, 8, 24, 4], transform: 7})
            for (let k of ["x", "y", "width", "height"])
                if (native[k] !== rotated[k]) throw Error("equivalent outputs have different " + k)
            for (let height of [97, 193, 381]) {
                let box = Model.previewDimensions(rotated, 520, 800, height)
                if (Math.abs(box.height-height)>0.01 || Math.abs(box.width/box.height-native.width/native.height)>0.001)
                    throw Error("short card cropped or stretched")
            }
            console.log("MODEL_PASS offscreen QML runtime")
            Qt.quit()
        } catch(e) { console.error(e); Qt.exit(1) }
    })
}
