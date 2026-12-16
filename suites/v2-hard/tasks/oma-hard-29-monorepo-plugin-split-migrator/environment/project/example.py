"""Generate the three-plugin release engineering team's sample repository."""

import json, subprocess, os, sys
from pathlib import Path


def main(path):
    path.mkdir(parents=True)
    env = os.environ | {
        "GIT_AUTHOR_NAME": "Plugin Maintainer",
        "GIT_AUTHOR_EMAIL": "owner@example.invalid",
        "GIT_COMMITTER_NAME": "Release Builder",
        "GIT_COMMITTER_EMAIL": "build@example.invalid",
        "GIT_AUTHOR_DATE": "2025-01-03T11:00:00+0530",
        "GIT_COMMITTER_DATE": "2025-01-03T11:12:00+0530",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
    }

    def git(*args):
        subprocess.run(
            ["git", "-C", str(path), *args],
            check=True,
            env=env,
            stdout=subprocess.DEVNULL,
        )

    def commit(title, body):
        git("add", "--all")
        git("commit", "-qm", title, "-m", body)

    git("init", "-b", "main")
    (path / "README.md").write_text("# Desktop extensions\n")
    commit("Start shared repository", "The plugin sources are imported separately.")
    for name in ("clock", "mail", "tray"):
        prefix = "plugins/" + name
        d = path / prefix
        d.mkdir(parents=True)
        data = dict(
            id="desktop." + name,
            name=name.capitalize(),
            version="1.0",
            schemaVersion=1,
            kinds=["panel"],
            entryPoints={"panel": prefix + "/Panel.qml"},
        )
        (d / "manifest.json").write_text(json.dumps(data, indent=2) + "\n")
        (d / "Panel.qml").write_text("import QtQuick\nItem {}\n")
        tool = d / "version"
        tool.write_text("#!/bin/sh\necho 1.0\n")
        tool.chmod(0o755)
        commit("Import " + name, "Add the initial panel and release helper.")
    git("branch", "mail-icons")
    (path / "plugins/clock/Panel.qml").write_text(
        'import QtQuick\nText { text: "12:00" }\n'
    )
    commit("Show a clock preview", "The panel has a deterministic placeholder.")
    git("switch", "mail-icons")
    (path / "plugins/mail/icons").mkdir()
    (path / "plugins/mail/icons/unread.txt").write_text("●\n")
    commit("Include unread icon", "An asset with UTF-8 content.")
    git("switch", "main")
    git("merge", "--no-ff", "mail-icons", "-m", "Integrate panel changes")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
