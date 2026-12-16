package main

import (
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
)

func sessionName() string {
	if strings.Contains(os.Getenv("XDG_CURRENT_DESKTOP"), "niri") {
		return "niri"
	}
	return "Hyprland"
}

func TestSessionIndexAndSearch(t *testing.T) {
	desktop := sessionName()
	dir := filepath.Join(os.Getenv("XDG_DATA_HOME"), "applications")
	entries := map[string]string{
		"Allowed":   "OnlyShowIn=Other;" + desktop + ";",
		"Blocked":   "NotShowIn=" + desktop + ";Else;",
		"Unrelated": "OnlyShowIn=" + desktop + "Extra;",
		"Both":      "OnlyShowIn=" + desktop + ";\nNotShowIn=" + desktop + ";",
		"Hidden":    "Hidden=true", "NoDisplay": "NoDisplay=true", "Ordinary": "",
	}
	for name, prop := range entries {
		body := "[Desktop Entry]\nType=Application\nName=Probe " + name + "\nExec=true\n" + prop + "\n"
		if err := os.WriteFile(filepath.Join(dir, name+".desktop"), []byte(body), 0644); err != nil {
			t.Fatal(err)
		}
	}
	Setup()
	for _, q := range []string{"", "probe"} {
		got := []string{}
		for _, item := range Query(nil, q, false, false, 0) {
			if strings.HasPrefix(item.Text, "Probe ") {
				got = append(got, item.Text)
			}
		}
		slices.Sort(got)
		if !slices.Equal(got, []string{"Probe Allowed", "Probe Ordinary"}) {
			t.Errorf("%q results %v", q, got)
		}
	}
	if wmi == nil {
		t.Fatalf("no workspace integration for %s", desktop)
	}
	bin := t.TempDir()
	t.Setenv("PATH", bin+":"+os.Getenv("PATH"))
	outputs := map[string]string{
		"hyprctl": "workspace ID 17 (17) on monitor DP-1",
		"niri":    "* 42",
	}
	for name, output := range outputs {
		if err := os.WriteFile(filepath.Join(bin, name), []byte("#!/bin/sh\necho '"+output+"'\n"), 0755); err != nil {
			t.Fatal(err)
		}
	}
	want := "17"
	if desktop == "niri" {
		want = "42"
	}
	if got := wmi.GetWorkspace(); got != want {
		t.Errorf("workspace for %s = %q, want %q", desktop, got, want)
	}
}

func TestSessionValidation(t *testing.T) {
	LoadConfig()
	for _, tc := range []struct {
		rule    string
		invalid bool
	}{
		{"OnlyShowIn=" + sessionName() + ";", true}, {"NotShowIn=" + sessionName() + ";", false},
		{"OnlyShowIn=Other;", false}, {"Hidden=true", false},
	} {
		path := filepath.Join(t.TempDir(), "partial.desktop")
		if err := os.WriteFile(path, []byte("[Desktop Entry]\nType=Application\nExec=true\n"+tc.rule+"\n"), 0644); err != nil {
			t.Fatal(err)
		}
		_, err := parseFile(path, "en_US", "en")
		if (err != nil) != tc.invalid {
			t.Errorf("nameless entry %q got %v", tc.rule, err)
		}
	}
}
