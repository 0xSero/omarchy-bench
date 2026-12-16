# Preserve newline conventions when replacing editor selections

Work in `/home/omarchy/src/plain-range-edit`. The editor calls `python3 replace.py FILE START END TEXT`. START and END are zero-based Unicode code-point offsets in the logical document, with CRLF counted as one LF and an optional UTF-8 BOM excluded. Replace [START,END) with TEXT (LF represents a newline). The document uses uniform LF or uniform CRLF. Encode using the original newline convention and retain the original BOM and trailing-newline state except where the explicit edit changes it. With no existing newline use LF. Invalid integer offsets or ranges exit 2 and preserve the original bytes. Successful edits exit 0.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
