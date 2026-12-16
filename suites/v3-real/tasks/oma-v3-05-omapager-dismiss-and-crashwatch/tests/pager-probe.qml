import QtQuick
import Quickshell
import "Plugin" as App
import "Plugin/Security.js" as Security

ShellRoot {
  App.Service { id: daemon }
  function check(condition, message) { if (!condition) throw Error(message) }
  function add(key, source, argv) {
    daemon.reserveLive(key)
    daemon.fixtureToasts.append({key: key, source: source, groupKey: source,
                                app: source, execArgv: JSON.stringify(argv || [])})
  }
  function runCase(mode) {
    const ipc = daemon.fixtureNotifications
    if (mode === "rapid") {
      check(ipc.dismissOne() === "none", "empty")
      add("a", "mail"); add("b", "build"); add("c", "mail")
      daemon.closeToast("a", "expired")
      for (const key of ["b", "c"]) {
        check(ipc.dismissOne() === "ok" && daemon.leaving[key] === "dismissed", key)
      }
      check(ipc.dismissOne() === "none" && daemon.fixtureToasts.count === 3, "departing")
      check(daemon.leaving.a === "expired", "earlier expiry")
    } else if (mode === "stack" || mode === "selected") {
      add("a", "chat"); add("b", "ci"); add("c", "ci"); add("d", "mail")
      daemon.expanded = true
      daemon.openDeck = mode === "selected" ? "mail" : "chat"
      daemon.closeToast("a", "expired")
      ipc.dismissAll()
      const wanted = mode === "selected" ? ["d"] : ["b", "c"]
      check(Object.keys(daemon.leaving).length === wanted.length + 1, "wrong deck size")
      for (const key of wanted) check(daemon.leaving[key] === "dismissed", "wrong live deck")
      check(daemon.leaving.a === "expired", "departing row reused")
    } else if (mode === "security") {
      const file = Quickshell.env("DROP_FILE")
      function parse(argv) { return JSON.stringify(Security.parseOmarchyExecArgv(JSON.stringify(argv))) }
      function accepts(argv, expected) { check(parse(argv) === JSON.stringify(expected), argv[0]) }
      accepts(["/usr/bin/xdg-open", file], ["xdg-open", file])
      accepts(["omarchy-agent-crash","2147483647","untrusted metadata"], ["omarchy-agent-crash","2147483647"])
      accepts(["satty", "-f", file], ["satty", "-f", file])
      for (const invalid of [["xdg-open","https://invalid.example"], ["xdg-open","--help"],
          ["xdg-open",file,"extra"], ["xdg-open",file+".desktop"], ["/tmp/xdg-open",file],
          ["omarchy-agent-crash","0"], ["omarchy-agent-crash","2147483648"], ["other", file]])
        accepts(invalid, null)
    } else {
      const args = mode.startsWith("taildrop") ? ["xdg-open", Quickshell.env("DROP_FILE")] :
                   ["omarchy-agent-crash", "741", "untrusted description"]
      add("action", "sender", args)
      daemon.activate("action")
      check(daemon.leaving.action === "activated", "activation")
    }
    console.log("pager passed " + mode)
  }
  Timer {
    interval: 20; running: true
    onTriggered: {
      try { runCase(Quickshell.env("CASE")); Qt.quit() }
      catch (e) { console.error(e); Qt.exit(1) }
    }
  }
}
