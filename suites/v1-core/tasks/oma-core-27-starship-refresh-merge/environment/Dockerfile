FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config
cat > .config/starship.toml <<'END_FILE'
add_newline = true
command_timeout = 350
format = "$directory$git_branch$git_status$character"

[directory]
truncation_length = 2
truncation_symbol = "…/"

[git_branch]
<<<<<<< personal
style = "bold purple"
=======
style = "bold yellow"
>>>>>>> refresh
format = "[$branch]($style) "

[character]
success_symbol = "[❯](bold cyan)"
error_symbol = "[✗](bold cyan)"

[git_status]
format = "[$all_status]($style)"
style = "yellow"
END_FILE
mkdir -p Recovery/starship
cat > Recovery/starship/base.toml <<'END_FILE'
add_newline = true
command_timeout = 200
format = "$directory$git_branch$character"

[directory]
truncation_length = 2
truncation_symbol = "…/"

[git_branch]
style = "italic cyan"
format = "[$branch]($style) "

[character]
success_symbol = "[❯](bold cyan)"
error_symbol = "[✗](bold cyan)"
END_FILE
mkdir -p Recovery/starship
cat > Recovery/starship/personal.toml <<'END_FILE'
add_newline = true
command_timeout = 200
format = "$directory$git_branch$character"

[directory]
truncation_length = 5
truncation_symbol = "…/"

[git_branch]
style = "bold purple"
format = "[$branch]($style) "

[character]
success_symbol = "[❯](bold blue)"
error_symbol = "[✗](bold cyan)"
END_FILE
mkdir -p Recovery/starship
cat > Recovery/starship/refresh.toml <<'END_FILE'
add_newline = true
command_timeout = 350
format = "$directory$git_branch$git_status$character"

[directory]
truncation_length = 2
truncation_symbol = "…/"

[git_branch]
style = "bold yellow"
format = "[$branch]($style) "

[character]
success_symbol = "[❯](bold cyan)"
error_symbol = "[✗](bold cyan)"

[git_status]
format = "[$all_status]($style)"
style = "yellow"
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
