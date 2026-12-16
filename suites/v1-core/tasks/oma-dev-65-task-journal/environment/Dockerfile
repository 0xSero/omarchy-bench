FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/task-journal'
cd '/home/omarchy/src/task-journal'
cat > tasks.py <<'FILE_EOF'
import sqlite3, sys

con = sqlite3.connect(sys.argv[1])
con.execute(
    "CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,title TEXT,done INTEGER DEFAULT 0)"
)
if sys.argv[2] == "add":
    print(con.execute("INSERT INTO tasks(title) VALUES(?)", (sys.argv[3],)).lastrowid)
elif sys.argv[2] == "list":
    print([])
FILE_EOF
cat > sample-keys.json <<'FILE_EOF'
{"enter":"done","u":"undo","n":"add"}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/task-journal'
SEED_PROJECT
WORKDIR /home/omarchy
