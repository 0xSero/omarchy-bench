#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/project
git apply --whitespace=nowarn - <<'UPSTREAM_PATCH'
diff --git a/Model.js b/Model.js
index 0076c41..07ffd04 100644
--- a/Model.js
+++ b/Model.js
@@ -54,9 +54,17 @@ function parseEnvelope(raw) {
 
 // A status subscription observes other clients too. Only an abandoned preview
 // may be adopted; a live TUI must retain its own confirmation and keyboard.
-function canConfirmPreview(pending, transactionId) {
+// ownedTransactionId is the preview this client started or asked to settle,
+// never one it merely adopted: an adopted preview stops being confirmable as
+// soon as the daemon reports another client holds it again.
+function canConfirmPreview(pending, ownedTransactionId) {
   var id = pending ? String(pending.transaction_id || "") : ""
-  return id !== "" && (id === transactionId || pending.reclaimable === true)
+  return id !== "" && (id === ownedTransactionId || pending.reclaimable === true)
+}
+
+// The daemon refuses to settle a preview another live client holds.
+function previewOwnedElsewhere(error) {
+  return /belongs to another client/.test(String((error || {}).message || ""))
 }
 
 function mirrorTarget(monitor) {
@@ -2146,6 +2154,7 @@ if (typeof module !== "undefined") {
     installProcessArgs: installProcessArgs,
     parseEnvelope: parseEnvelope,
     canConfirmPreview: canConfirmPreview,
+    previewOwnedElsewhere: previewOwnedElsewhere,
     monitorStateSignature: monitorStateSignature,
     monitorSnapshotsMatch: monitorSnapshotsMatch,
     hiddenDisplays: hiddenDisplays,
diff --git a/Panel.qml b/Panel.qml
index bb30f78..f13d79b 100644
--- a/Panel.qml
+++ b/Panel.qml
@@ -131,6 +131,9 @@ Panel {
   property bool creatingProfile: false
   property string saveName: ""
   property string previewTransaction: ""
+  // The preview this panel started or asked to settle, as opposed to one it
+  // adopted while the daemon offered it as reclaimable.
+  property string ownedPreviewTransaction: ""
   property string previewKind: ""
   property string previewDeadline: ""
   property int previewSeconds: 0
@@ -1686,6 +1689,7 @@ Panel {
       if (!root.previewCoordinator.keep()) root.previewPending = false
       return
     }
+    root.ownedPreviewTransaction = root.previewTransaction
     root.send("commit", {
       transaction_id: root.previewTransaction,
       save: root.previewKind === "draft"
@@ -1700,11 +1704,13 @@ Panel {
       if (!root.previewCoordinator.revert()) root.previewPending = false
       return
     }
+    root.ownedPreviewTransaction = root.previewTransaction
     root.send("revert", { transaction_id: root.previewTransaction }, { kind: root.previewKind })
   }
 
   function clearPreview(reload) {
     root.previewTransaction = ""
+    root.ownedPreviewTransaction = ""
     root.previewKind = ""
     root.previewDeadline = ""
     root.previewSeconds = 0
@@ -1751,7 +1757,12 @@ Panel {
     if (id !== "") {
       var coordinated = root.previewCoordinator
         && String(root.previewCoordinator.transactionId || "") === id
-      if (!coordinated && !Model.canConfirmPreview(pending, root.previewTransaction)) return
+      if (!coordinated && !Model.canConfirmPreview(pending, root.ownedPreviewTransaction)) {
+        // Another client holds the preview this panel adopted, such as a TUI
+        // whose connection came back. Leave its confirmation to that client.
+        if (root.previewTransaction === id && !root.previewPending) root.clearPreview(false)
+        return
+      }
       // The shell service recovers abandoned previews when it is available.
       if (!coordinated && root.previewTransaction !== id
           && root.previewCoordinatorReady("keep")) return
@@ -1805,6 +1816,10 @@ Panel {
       if (method === "editor_state") root.editorLoading = false
       if (method === "edit_profile") root.editPending = false
       if (method === "preview" || method === "commit" || method === "revert") root.previewPending = false
+      if ((method === "commit" || method === "revert") && Model.previewOwnedElsewhere(envelope.error)) {
+        root.clearPreview(false)
+        return
+      }
       if (method === "set_profile_auto") root.profileModePending = false
       if (method === "set_rotation") root.rotationLockPending = false
       root.lastError = String(envelope.error.message || Strings.t("error.requestFailed", "hyprmoncfg request failed"))
@@ -1856,6 +1871,7 @@ Panel {
     } else if (method === "preview") {
       var transaction = envelope.result || {}
       root.previewTransaction = String(transaction.id || "")
+      root.ownedPreviewTransaction = root.previewTransaction
       root.previewKind = String(context.kind || "profile")
       root.previewDeadline = String(transaction.deadline || "")
       root.previewPending = false
diff --git a/PreviewGuard.qml b/PreviewGuard.qml
index e0b4d6d..2d98059 100644
--- a/PreviewGuard.qml
+++ b/PreviewGuard.qml
@@ -57,6 +57,9 @@ Item {
     root.panelExpanded = value === true
   }
   property string transactionId: ""
+  // The transaction this connection started or has asked the daemon to
+  // settle. Anything else shown here was only adopted while reclaimable.
+  property string ownedTransactionId: ""
   property string profileName: ""
   property string deadline: ""
   property int seconds: 0
@@ -235,7 +238,11 @@ Item {
     if (root.send("commit", {
       transaction_id: root.transactionId,
       save: root.saveOnCommit
-    }) !== "") return true
+    }) !== "") {
+      // Settling an adopted preview reclaims it for this connection.
+      root.ownedTransactionId = root.transactionId
+      return true
+    }
     root.actionPending = false
     root.actionError = Strings.t("preview.couldNotKeep", "Could not keep this display layout.")
     return false
@@ -253,7 +260,10 @@ Item {
     }
     root.actionPending = true
     root.actionError = ""
-    if (root.send("revert", { transaction_id: root.transactionId }) !== "") return true
+    if (root.send("revert", { transaction_id: root.transactionId }) !== "") {
+      root.ownedTransactionId = root.transactionId
+      return true
+    }
     root.actionPending = false
     root.actionError = Strings.t("preview.couldNotRestore", "Could not restore the previous display layout.")
     return false
@@ -261,6 +271,7 @@ Item {
 
   function clear() {
     root.transactionId = ""
+    root.ownedTransactionId = ""
     root.profileName = ""
     root.deadline = ""
     root.seconds = 0
@@ -284,7 +295,12 @@ Item {
   function syncPreview(pending) {
     var id = pending ? String(pending.transaction_id || "") : ""
     if (id !== "") {
-      if (!Model.canConfirmPreview(pending, root.transactionId)) return
+      if (!Model.canConfirmPreview(pending, root.ownedTransactionId)) {
+        // Another client holds the preview it was offering, such as a TUI
+        // whose connection came back. Leave the confirmation to that client.
+        if (root.transactionId === id && !root.actionPending) root.clear()
+        return
+      }
       if (root.transactionId !== id) {
         root.actionError = ""
         root.totalSeconds = 30
@@ -353,7 +369,8 @@ Item {
         root.requestFinished(false, message)
       } else if (method === "commit" || method === "revert") {
         root.actionPending = false
-        root.actionError = message
+        if (Model.previewOwnedElsewhere(envelope.error)) root.clear()
+        else root.actionError = message
       }
       return
     }
@@ -385,6 +402,7 @@ Item {
     } else if (method === "preview") {
       var transaction = envelope.result || ({})
       root.transactionId = String(transaction.id || root.transactionId || "")
+      root.ownedTransactionId = root.transactionId
       root.deadline = String(transaction.deadline || root.deadline || "")
       root.requestPending = false
       root.stage = "confirm"
diff --git a/tests/model.test.js b/tests/model.test.js
index 49dd2f4..7d1c670 100644
--- a/tests/model.test.js
+++ b/tests/model.test.js
@@ -1232,7 +1232,7 @@ test("display previews keep a shell-level confirmation across monitor rebuilds",
   assert.match(panel, /root\.previewCoordinator\.connected === true/)
   assert.match(panel, /!root\.previewCoordinator \|\| !root\.previewCoordinator\.connected/)
   assert.match(guard, /root\.stage = "applying"/)
-  assert.match(guard, /Model\.canConfirmPreview\(pending, root\.transactionId\)/)
+  assert.match(guard, /Model\.canConfirmPreview\(pending, root\.ownedTransactionId\)/)
   // The guard owns keys and lifecycle; its dialog is drawn by PreviewConfirmCard.
   const card = fs.readFileSync(path.join(__dirname, "..", "PreviewConfirmCard.qml"), "utf8")
   assert.match(guard, /PreviewConfirmCard \{\s+id: dialog/)
@@ -2572,3 +2572,69 @@ test('the display canvas labels per-display workspaces by slot and keeps IDs els
   assert.match(canvas, /root\.slotLabels && card\.chipsFit \? Model\.workspaceSlot\(modelData\)/)
   assert.match(canvas, /registerChip\(String\(modelData\), chip\)/)
 })
+
+// Issue #54: a TUI whose connection blips makes its preview reclaimable for a
+// moment. Once the TUI (or anyone else) holds it again, the guard must step
+// aside instead of offering a Keep the daemon will refuse.
+test("the guard drops an adopted preview once another client holds it again", () => {
+  const guard = previewGuard()
+  const preview = { transaction_id: "tui", deadline: new Date(Date.now() + 10000).toISOString(), profile_name: "Desk", reclaimable: true }
+  guard.receive({ type: "event", event: "status", data: { daemon: { preview } } })
+  assert.equal(guard.root.stage, "confirm")
+  guard.receive({ type: "event", event: "status", data: { daemon: { preview: { ...preview, reclaimable: false } } } })
+  assert.equal(guard.root.opened, false)
+  assert.equal(guard.root.transactionId, "")
+  assert.equal(guard.root.keep(), false)
+  assert.equal(guard.requests.filter(request => request.method === "commit").length, 0)
+})
+
+test("the guard keeps its own preview and an adopted one it is confirming", () => {
+  const guard = previewGuard()
+  const deadline = new Date(Date.now() + 10000).toISOString()
+  guard.root.startDraftPreview({ name: "Desk" }, 10)
+  guard.receive({ type: "response", id: guard.requests[0].id, result: { id: "ours", deadline } })
+  guard.receive({ type: "event", event: "status", data: { daemon: { preview: { transaction_id: "ours", deadline, reclaimable: false } } } })
+  assert.equal(guard.root.stage, "confirm")
+
+  const adopted = previewGuard()
+  const preview = { transaction_id: "orphan", deadline, reclaimable: true }
+  adopted.receive({ type: "event", event: "status", data: { daemon: { preview } } })
+  assert.equal(adopted.root.keep(), true)
+  // The commit itself reclaims the transaction for this connection.
+  adopted.receive({ type: "event", event: "status", data: { daemon: { preview: { ...preview, reclaimable: false } } } })
+  assert.equal(adopted.root.stage, "confirm")
+  // A failed save leaves the preview armed and now owned by this connection.
+  adopted.receive({ type: "response", id: adopted.requests[0].id, error: { message: "could not save profile" } })
+  adopted.receive({ type: "event", event: "status", data: { daemon: { preview: { ...preview, reclaimable: false } } } })
+  assert.equal(adopted.root.stage, "confirm")
+  assert.equal(adopted.root.actionError, "could not save profile")
+  assert.equal(adopted.root.revert(), true)
+})
+
+test("the guard steps aside when the daemon says another client holds the preview", () => {
+  const guard = previewGuard()
+  guard.root.syncPreview({ transaction_id: "tui", reclaimable: true })
+  assert.equal(guard.root.keep(), true)
+  guard.receive({ type: "response", id: guard.requests[0].id,
+    error: { code: "operation_failed", message: "interactive preview belongs to another client" } })
+  assert.equal(guard.root.opened, false)
+  assert.equal(guard.root.transactionId, "")
+})
+
+test("the panel drops an adopted preview once another client holds it again", () => {
+  const cleared = []
+  const root = { previewTransaction: "", ownedPreviewTransaction: "", previewPending: false, opened: true,
+    previewCoordinator: null, previewCoordinatorReady: () => false,
+    updatePreviewClock() {}, clearPreview(reload) { cleared.push(reload); root.previewTransaction = "" } }
+  const sync = panelFunction("syncDaemonPreview", root, { previewTimer: { start() {} }, previewRecoveryTimer: { running: false, start() {} } })
+  sync({ transaction_id: "tui", reclaimable: true })
+  assert.equal(root.previewTransaction, "tui")
+  sync({ transaction_id: "tui", reclaimable: false })
+  assert.equal(root.previewTransaction, "")
+  assert.deepEqual(cleared, [false])
+
+  root.ownedPreviewTransaction = "ours"
+  root.previewTransaction = "ours"
+  sync({ transaction_id: "ours", reclaimable: false })
+  assert.equal(root.previewTransaction, "ours")
+})
UPSTREAM_PATCH
