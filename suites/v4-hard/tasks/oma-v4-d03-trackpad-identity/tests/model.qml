import QtQuick
import "Model.js" as Model
Item {
    Component.onCompleted: Qt.callLater(function() {
        for (let name of ["bcm5974", "apple-mtp-multi-touch", "apple-spi-trackpad"]) {
            let mice = [{ name: "bcm5974-mouse" }, {name: "usb-mouse"}, {name: name}]
            if (Model.parseTouchpadDevice(JSON.stringify({mice})) !== name) {
                console.error("wrong selected interface", name)
                Qt.exit(1); return
            }
        }
        console.log("BENCH_PASS installed panel parser on mixed HID lists")
        Qt.quit()
    })
}
