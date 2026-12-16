# Route gateway requests through chained local model aliases

Work in `/home/omarchy/src/gateway-aliases`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. models maps canonical IDs to backend URLs; aliases maps friendly names to other aliases or models. Resolve only the requested name, following aliases until a model is reached. A canonical model always wins over a same-name alias. Return {"model": canonical ID, "backend": URL}. An unknown target or a cycle on the requested route is invalid. Unrelated dangling aliases and cycles must not affect a working route. For the invalid inputs described above, exit 2 with empty stdout.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
