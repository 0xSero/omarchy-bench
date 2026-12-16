# Assemble offline chat streams with interleaved tool calls

Work in `/home/omarchy/src/stream-assembler`. A captured OpenAI-compatible SSE transcript is piped into `python3 collect.py`. Each data line carries one JSON chunk or [DONE]. Ignore comments, blank lines, non-data fields, empty choices and choices with index other than 0. For choice 0 concatenate content fragments, and merge delta.tool_calls by numeric index: retain the supplied id, concatenate function.name and function.arguments fragments literally. Emit {"content":string,"tools":[{"id":string,"name":string,"arguments":string}]} in tool-index order. A valid stream ends at [DONE]; ignore subsequent input. Missing [DONE] or malformed JSON before it must exit 2 with no stdout. Accept LF and CRLF.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
