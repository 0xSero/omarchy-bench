# Persist keyboard task actions across TUI restarts

Work in `/home/omarchy/src/task-journal`. The TUI calls `python3 tasks.py DATABASE add TITLE`, `done ID`, `undo ID` or `list`. Keep the existing SQLite tasks(id,title,done) schema and existing rows. Add creates a pending row and prints its integer ID. Done/undo are idempotent and print nothing; an unknown ID exits 2. List writes a JSON array with integer id, literal title and boolean done, sorted pending first then ascending id within each state. Text may include quotes or Unicode. Changes must survive separate invocations.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
