import QtQuick
import Quickshell
Scope {
    PreviewGuard { id: guard }
    Panel { id: editor }
    Timer {
        interval: 350; running: true
        onTriggered: {
            try {
                for (let id of ["first", "replacement"]) {
                    let pending = { transaction_id: id, reclaimable: true, profile_name: "Desk",
                                    deadline: new Date(Date.now()+45000).toISOString() }
                    editor.syncDaemonPreview(pending)
                    if (editor.previewTransaction !== id) throw Error("standalone panel skipped orphan")
                    guard.syncPreview(pending)
                    if (!guard.opened || guard.transactionId !== id) throw Error("orphan was not adopted")
                    guard.syncPreview(Object.assign({}, pending, {transaction_id: "unrelated", reclaimable:false}))
                    if (guard.transactionId !== id) throw Error("unrelated preview dismissed current one")
                    guard.syncPreview(Object.assign({},pending,{reclaimable:false}))
                    editor.syncDaemonPreview(Object.assign({},pending,{reclaimable:false}))
                    if (editor.previewTransaction !== "") throw Error("standalone panel retained reclaimed preview")
                    if (guard.opened || guard.transactionId || guard.keep()) throw Error("stale confirmation")
                }
                console.log("BENCH_PASS repeated adopted, foreign and reclaimed status events")
                Qt.quit()
            } catch(e) { console.error(e); Qt.exit(1) }
        }
    }
}
