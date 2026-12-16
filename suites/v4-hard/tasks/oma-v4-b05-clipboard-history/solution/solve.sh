#!/bin/bash
set -eu
cd /home/omarchy/elephant
git apply - <<'UPSTREAM_PATCH'
diff --git a/internal/providers/clipboard/clipboard.go b/internal/providers/clipboard/clipboard.go
index 58e4d56..e247ec7 100644
--- a/internal/providers/clipboard/clipboard.go
+++ b/internal/providers/clipboard/clipboard.go
@@ -452,6 +452,7 @@ func Activate(single bool, identifier, action string, query string, args string,
 		}
 	case ActionRemove:
 		mu.Lock()
+		defer mu.Unlock()
 
 		if _, ok := clipboardhistory[identifier]; ok {
 			if clipboardhistory[identifier].Img != "" {
@@ -468,38 +469,35 @@ func Activate(single bool, identifier, action string, query string, args string,
 				}
 			}
 
-			saveToFile()
+			saveToFileLocked()
 		}
-
-		mu.Unlock()
 	case ActionUnpin:
 		mu.Lock()
+		defer mu.Unlock()
 
 		if val, ok := clipboardhistory[identifier]; ok {
 			val.Pinned = false
 
-			saveToFile()
+			saveToFileLocked()
 		}
 
 		setupModes()
-
-		mu.Unlock()
 	case ActionPin:
 		mu.Lock()
+		defer mu.Unlock()
 
 		if val, ok := clipboardhistory[identifier]; ok {
 			val.Pinned = true
 
-			saveToFile()
+			saveToFileLocked()
 		}
 
 		if !slices.Contains(availableModes, ActionPinnedOnly) {
 			availableModes = append(availableModes, ActionPinnedOnly)
 		}
-
-		mu.Unlock()
 	case ActionRemoveAll:
 		mu.Lock()
+		defer mu.Unlock()
 
 		for k, v := range clipboardhistory {
 			if v.Pinned {
@@ -513,10 +511,9 @@ func Activate(single bool, identifier, action string, query string, args string,
 			}
 		}
 
-		saveToFile()
+		saveToFileLocked()
 		currentMode = ActionCombined
 		setupModes()
-		mu.Unlock()
 	case ActionCopy:
 		cmd := exec.Command("sh", "-c", config.Command)
 
diff --git a/internal/providers/clipboard/clipboard_test.go b/internal/providers/clipboard/clipboard_test.go
new file mode 100644
index 0000000..c61481e
--- /dev/null
+++ b/internal/providers/clipboard/clipboard_test.go
@@ -0,0 +1,51 @@
+package main
+
+import (
+	"path/filepath"
+	"testing"
+	"time"
+)
+
+func TestActivateRemoveDoesNotDeadlock(t *testing.T) {
+	const identifier = "item"
+
+	oldConfig := config
+	oldFile := file
+	oldHistory := clipboardhistory
+	oldModes := availableModes
+	oldMode := currentMode
+	t.Cleanup(func() {
+		config = oldConfig
+		file = oldFile
+		clipboardhistory = oldHistory
+		availableModes = oldModes
+		currentMode = oldMode
+	})
+
+	config = &Config{MaxItems: 100}
+	file = filepath.Join(t.TempDir(), "clipboard.gob")
+	clipboardhistory = map[string]*Item{
+		identifier: {
+			Content: "delete me",
+			Time:    time.Now(),
+		},
+	}
+	availableModes = []string{ActionCombined, ActionTextOnly}
+	currentMode = ActionCombined
+
+	done := make(chan struct{})
+	go func() {
+		Activate(false, identifier, ActionRemove, "", "", 0, nil)
+		close(done)
+	}()
+
+	select {
+	case <-done:
+	case <-time.After(time.Second):
+		t.Fatal("removing a clipboard item deadlocked")
+	}
+
+	if _, ok := clipboardhistory[identifier]; ok {
+		t.Fatal("clipboard item was not removed")
+	}
+}
UPSTREAM_PATCH
