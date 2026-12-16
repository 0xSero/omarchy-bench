import QtQuick
import Quickshell
import "plugin" as Plugin

ShellRoot {
    Plugin.Service {
        id: service
        property var sent: []
        // Capture at the Web API boundary. Device selection, optimistic state,
        // queueing and volume control all run inside the production Service.
        function apiAction(method, path, query, body, successText, callback) {
            if (path === "/me/player/volume")
                sent.push([query.device_id, query.volume_percent])
        }
    }
    Timer {
        interval: 25
        running: true
        onTriggered: {
            function dispatch(checked) {
                service.daemon.credentialsChecked = checked
                service.daemon.credentialsAvailable = false
                service.pendingPlaybackBody = {uris:["spotify:track:example"]}
                service.pendingPlaybackSerial = 7
                service.dispatchPendingPlayback(7)
                if (service.pendingPlaybackBody || service.pendingPlaybackSerial)
                    throw Error("Rejected request stayed pending")
                return service.lastError
            }
            var waiting = dispatch(false)
            if (!/check|pending|wait/i.test(waiting) || /approve/i.test(waiting))
                throw Error("Pending credentials: " + waiting)
            var denied = dispatch(true)
            if (!/approv|settings|authoriz/i.test(denied))
                throw Error("No local approval: " + denied)
            console.log("PASS pending versus unavailable credentials")
            function speaker(id, percent) {
                service.remotePlayback = {device:{id:id,name:"Speaker",active:true,type:"Speaker",supportsVolume:true,volumePercent:percent}}
                service.toggleMute()
            }
            speaker("office123", 42)
            speaker("studio123", 2)
            speaker("office123", 0)
            speaker("studio123", 0)
            var expected = [["office123",0],["studio123",0],["office123",42],["studio123",2]]
            if (JSON.stringify(service.sent) !== JSON.stringify(expected))
                throw Error("Volume commands: " + JSON.stringify(service.sent))
            console.log("PASS per-device mute and restore")
            console.log("PLAYBACK_PASS")
            Qt.quit()
        }
    }
}
