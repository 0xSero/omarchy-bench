package main

import (
	"os"
	"path/filepath"
	"slices"
	"testing"
)

func freshHistory(t *testing.T) string {
	t.Helper()
	dir := t.TempDir()
	config = &Config{MaxItems: 100}
	file = filepath.Join(dir, "history.gob")
	clipboardhistory = map[string]*Item{"text": {Content: "sample"}}
	currentMode = ActionCombined
	setupModes()
	return dir
}

func edit(id, action string) { Activate(false, id, action, "", "", 0, nil) }

func restart(t *testing.T) {
	t.Helper()
	if _, err := os.Stat(file); err != nil {
		t.Fatal("no saved clipboard history", err)
	}
	clipboardhistory = map[string]*Item{}
	loadFromFile()
	setupModes()
}

func TestEditsPersist(t *testing.T) {
	freshHistory(t)
	for _, step := range []struct {
		action string
		pinned bool
	}{
		{ActionPin, true}, {ActionPin, true}, {ActionUnpin, false}, {ActionUnpin, false},
	} {
		edit("text", step.action)
		restart(t)
		v := clipboardhistory["text"]
		if v == nil || v.Content != "sample" || v.Pinned != step.pinned ||
			slices.Contains(availableModes, ActionPinnedOnly) != step.pinned {
			t.Fatalf("edit %s lost state: item=%+v modes=%v", step.action, v, availableModes)
		}
	}
}

func imageItem(t *testing.T, dir, name string, pinned bool) string {
	t.Helper()
	img := filepath.Join(dir, name)
	if err := os.WriteFile(img, []byte(name), 0600); err != nil {
		t.Fatal(err)
	}
	clipboardhistory[name] = &Item{Img: img, Pinned: pinned}
	return img
}

func TestClearRetainsPinnedImage(t *testing.T) {
	dir := freshHistory(t)
	keep := imageItem(t, dir, "keep", true)
	drop := imageItem(t, dir, "drop", false)
	saveToFile()
	currentMode = ActionImagesOnly
	edit("", ActionRemoveAll)
	if currentMode != ActionCombined {
		t.Fatal("did not return to combined mode")
	}
	restart(t)
	if len(clipboardhistory) != 1 || clipboardhistory["keep"] == nil || !clipboardhistory["keep"].Pinned {
		t.Fatalf("bulk edit did not persist just the pinned item: %v", clipboardhistory)
	}
	if _, err := os.Stat(drop); !os.IsNotExist(err) {
		t.Fatalf("discarded image still exists: %v", err)
	}
	if b, err := os.ReadFile(keep); err != nil || string(b) != "keep" {
		t.Fatal("pinned image lost", err)
	}
}

func TestDeleteImageChangesMode(t *testing.T) {
	dir := freshHistory(t)
	img := imageItem(t, dir, "last-image", false)
	setupModes()
	currentMode = ActionImagesOnly
	saveToFile()
	edit("last-image", ActionRemove)
	if currentMode != ActionCombined || slices.Contains(availableModes, ActionImagesOnly) {
		t.Fatal("stale image mode")
	}
	edit("last-image", ActionRemove)
	restart(t)
	if len(clipboardhistory) != 1 || clipboardhistory["text"] == nil {
		t.Fatal("deleted item returned on restart")
	}
	if _, err := os.Stat(img); !os.IsNotExist(err) {
		t.Fatal("orphaned image", err)
	}
}
