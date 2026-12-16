# Turn corrected dictation segments into action items

Work in `/home/omarchy/src/dictation-actions`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. Voxtype has already segmented the utterance into JSON records {"type":"word"|"literal"|"command","text":string}. In word mode omit whole tokens um and uh case-insensitively. Keep all other words and all literal segments verbatim (a literal may contain spaces). A command "scratch" removes the last retained segment of the current item; "next" ends that item; "finish" ends the item and stops processing. Flush the last item at EOF. Join retained segments with a single space, skipping items with no segments. Emit {"items":[strings]}.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
