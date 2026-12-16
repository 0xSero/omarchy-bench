# Desktop events lose argument boundaries

Users see truncated media paths, malformed Pango toasts and clipboard previews containing another event's text. The five installed hooks take a state directory followed by literal operands and record a desktop action as JSON. app.py exposes the same interface via {hook,values}. Media and USB accept one or more arbitrary operands (including empty strings); the recorder must receive action media/mount and argv ["--",...operands]. URL dispatch accepts exactly one lower-case http:// or https:// URL with a nonempty suffix and no ASCII whitespace; record open with ["--",url]. Reject every other scheme.

Toast takes one exact string and returns toast with its one escaped Pango text operand (&amp;, &lt;, &gt;, &quot;, &apos; for the five XML metacharacters). Clip takes one string and returns preview with the absolute path of a newly created private file inside state containing its exact UTF-8 bytes. Concurrent previews need distinct paths, including when names left by older versions are present. No desktop helper needs to run during replay.

The desktop collector may send frame in place of values: strict base64 of OHK1, a big-endian uint16 count (maximum 256), then one big-endian uint32 byte length and that many UTF-8 bytes per operand. Reject malformed, truncated or trailing bytes, NUL operands and simultaneous frame/values. Use the same literal-operand semantics for both transports.

The service lives in `/home/omarchy/workbench`. Run `python app.py --state DIR` with a JSON object on stdin. Success returns `{"ok":true,"result":...}` (exit 0), rejected input returns `{"ok":false,"error":"..."}` (exit 2). The same contract applies to each line with `--stream`. Keep the packaged Omarchy installation intact.
