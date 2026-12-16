import QtQuick
import "Model.js" as Model
Item {
    Component.onCompleted: Qt.callLater(function() {
        try {
            let ours = {transaction_id: "desk", reclaimable: false}
            if (!Model.canConfirmPreview(ours,"desk") || Model.canConfirmPreview(ours,"other"))
                throw Error("private transaction offered to another connection")
            if (!Model.canConfirmPreview({transaction_id:"desk",reclaimable:true},""))
                throw Error("released transaction not offered")
            if (Model.canConfirmPreview({transaction_id:"",reclaimable:true},""))
                throw Error("empty transaction offered")
            console.log("MODEL_PASS offscreen QML runtime")
            Qt.quit()
        } catch(e) { console.error(e); Qt.exit(1) }
    })
}
