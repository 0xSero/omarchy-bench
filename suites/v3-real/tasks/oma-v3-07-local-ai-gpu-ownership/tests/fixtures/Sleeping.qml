import QtQuick
import "Model.js" as Model
import "Snapshot.js" as Result

Item {
    Component.onCompleted: Qt.callLater(function() {
        for (var view of ["home", "gpus"]) {
            var fields = Model.build(Result.snapshot, {view:view}).rows.filter(r => r.type === "field")
            var sleeping = fields.filter(r => /asleep|suspend|sleep/i.test(r.value))
            if (sleeping.length !== 5 || sleeping.some(r => r.warn || /free/i.test(r.value))) {
                console.error("Incorrect sleeping-card state on " + view + ": " + JSON.stringify(fields))
                Qt.exit(1)
                return
            }
        }
        console.log("MODEL_SLEEP_PASS")
        Qt.quit()
    })
}
