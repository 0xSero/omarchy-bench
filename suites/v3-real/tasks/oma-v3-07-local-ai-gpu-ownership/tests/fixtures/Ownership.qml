import QtQuick
import Quickshell
ShellRoot {
    id: harness
    FloatingWindow {
        implicitWidth: 620
        implicitHeight: 1400
        Loader { id: loader; source: "Panel.qml"; onLoaded: item.open() }
    }
    function labels(o, result) {
        if (typeof o.text === "string" && o.visible && o.color !== undefined) result.push(o)
        var children = o.children || []
        for (var i = 0; i < children.length; i++) labels(children[i], result)
    }
    Timer {
        interval: 120
        repeat: true
        running: true
        property int stage: 0
        onTriggered: {
            var p = loader.item
            if (!p || !p.snap.gpus || !p.snap.gpus.length) return
            var fields = p.view.rows.filter(r => r.type === "field")
            var captions = []
            harness.labels(p, captions)
            function requireLabel(pattern, color) {
                var hit = captions.find(x => pattern.test(x.text) && (!color || String(x.color) === String(color)))
                if (!hit) throw Error("missing " + pattern + " at " + color + "; text: " + captions.map(x=>x.text).join(" / "))
            }
            try {
                var cards = fields.filter(r => /3090|NVIDIA/i.test(r.label))
                var expect = [/free/i, /Maple Chat/i, /render-team/i, /denoise/i, /asleep|sleep|suspend/i]
                if (cards.length !== 5) throw Error("expected five GPU rows: " + JSON.stringify(fields))
                // Match by row membership, so a holder cannot migrate to a sibling label.
                if (new Set(cards.map(row => row.label)).size !== 5) throw Error("Identical cards lack identifiers")
                for (var j = 0; j < expect.length; j++)
                    if (!expect[j].test(cards[j].value)) throw Error("wrong owner on " + cards[j].label + ": " + cards[j].value)
                var palette = [p.ink, p.valueTone, p.alertTone].map(x => String(x))
                if (new Set(palette).size !== 3) throw Error("Ownership colors are indistinguishable")
                requireLabel(/free/i, p.valueTone)
                requireLabel(/running.*Maple Chat/i, p.ink)
                requireLabel(/render-team/i, p.alertTone)
                requireLabel(/denoise/i, p.alertTone)
                requireLabel(/asleep|sleep|suspend/i, null)
                console.log("PASS rendered " + (stage === 0 ? "home" : "hardware") + " ownership")
                if (stage++ === 0) p.ui = {view:"gpus"}
                else { console.log("OWNERSHIP_PASS"); Qt.quit() }
            } catch (e) { console.error("FAIL ownership: " + e); Qt.exit(1) }
        }
    }
}
