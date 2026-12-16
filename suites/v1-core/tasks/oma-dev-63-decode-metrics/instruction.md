# Correct the token timing summary for local model runs

Work in `/home/omarchy/src/decode-metrics`. Use `python3 tool.py [INPUT.json]`. With no argument it reads one JSON value from stdin. Write one JSON value to stdout on success. Each record has model, status, start_ms, first_ms, end_ms and tokens. Use only status "ok" with start_ms <= first_ms < end_ms and tokens >= 2. Group by model. Report runs, median ttft_ms (first minus start, arithmetic midpoint for even samples) and decode_tps rounded to three decimals. Decode throughput is total post-first tokens divided by total post-first seconds. Omit models with no usable runs.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
