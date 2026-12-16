#!/usr/bin/env bash
# Yield abandoned previews but fail to claim the pending Keep or Revert on the guard connection.
set -euo pipefail
cd /home/omarchy/project
git apply --whitespace=nowarn - <<'PARTIAL_REPAIR'
--- a/Model.js
+++ b/Model.js
@@ -54,9 +54,17 @@
 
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
@@ -2146,6 +2154,7 @@
     installProcessArgs: installProcessArgs,
     parseEnvelope: parseEnvelope,
     canConfirmPreview: canConfirmPreview,
+    previewOwnedElsewhere: previewOwnedElsewhere,
     monitorStateSignature: monitorStateSignature,
     monitorSnapshotsMatch: monitorSnapshotsMatch,
     hiddenDisplays: hiddenDisplays,
--- a/PreviewGuard.qml
+++ b/PreviewGuard.qml
@@ -57,6 +57,9 @@
     root.panelExpanded = value === true
   }
   property string transactionId: ""
+  // The transaction this connection started or has asked the daemon to
+  // settle. Anything else shown here was only adopted while reclaimable.
+  property string ownedTransactionId: ""
   property string profileName: ""
   property string deadline: ""
   property int seconds: 0
@@ -235,7 +238,11 @@
     if (root.send("commit", {
       transaction_id: root.transactionId,
       save: root.saveOnCommit
-    }) !== "") return true
+    }) !== "") {
+      // Settling an adopted preview reclaims it for this connection.
+      // Await the next status before claiming the transaction.
+      return true
+    }
     root.actionPending = false
     root.actionError = Strings.t("preview.couldNotKeep", "Could not keep this display layout.")
     return false
@@ -253,7 +260,10 @@
     }
     root.actionPending = true
     root.actionError = ""
-    if (root.send("revert", { transaction_id: root.transactionId }) !== "") return true
+    if (root.send("revert", { transaction_id: root.transactionId }) !== "") {
+      // Await the next status before claiming the transaction.
+      return true
+    }
     root.actionPending = false
     root.actionError = Strings.t("preview.couldNotRestore", "Could not restore the previous display layout.")
     return false
@@ -261,6 +271,7 @@
 
   function clear() {
     root.transactionId = ""
+    root.ownedTransactionId = ""
     root.profileName = ""
     root.deadline = ""
     root.seconds = 0
@@ -284,7 +295,12 @@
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
@@ -353,7 +369,8 @@
         root.requestFinished(false, message)
       } else if (method === "commit" || method === "revert") {
         root.actionPending = false
-        root.actionError = message
+        if (Model.previewOwnedElsewhere(envelope.error)) root.clear()
+        else root.actionError = message
       }
       return
     }
@@ -385,6 +402,7 @@
     } else if (method === "preview") {
       var transaction = envelope.result || ({})
       root.transactionId = String(transaction.id || root.transactionId || "")
+      // Await the next status before claiming the transaction.
       root.deadline = String(transaction.deadline || root.deadline || "")
       root.requestPending = false
       root.stage = "confirm"
--- a/Panel.qml
+++ b/Panel.qml
@@ -131,6 +131,9 @@
   property bool creatingProfile: false
   property string saveName: ""
   property string previewTransaction: ""
+  // The preview this panel started or asked to settle, as opposed to one it
+  // adopted while the daemon offered it as reclaimable.
+  property string ownedPreviewTransaction: ""
   property string previewKind: ""
   property string previewDeadline: ""
   property int previewSeconds: 0
@@ -1686,6 +1689,7 @@
       if (!root.previewCoordinator.keep()) root.previewPending = false
       return
     }
+    root.ownedPreviewTransaction = root.previewTransaction
     root.send("commit", {
       transaction_id: root.previewTransaction,
       save: root.previewKind === "draft"
@@ -1700,11 +1704,13 @@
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
@@ -1751,7 +1757,12 @@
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
@@ -1805,6 +1816,10 @@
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
@@ -1856,6 +1871,7 @@
     } else if (method === "preview") {
       var transaction = envelope.result || {}
       root.previewTransaction = String(transaction.id || "")
+      root.ownedPreviewTransaction = root.previewTransaction
       root.previewKind = String(context.kind || "profile")
       root.previewDeadline = String(transaction.deadline || "")
       root.previewPending = false
PARTIAL_REPAIR
