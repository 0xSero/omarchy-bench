# Errata: `oma-hard-19-forensic-compromise-reconstruction`

The task in `../tasks/oma-hard-19-forensic-compromise-reconstruction/` is
published exactly as it was benchmarked. The `v2-hard` scores in
`results/v2-hard/` were produced with it.

Its verifier (`tests/test_outputs.py`) rebuilds the evidence capture from
`/home/omarchy/workbench/capture`. That directory is inside the agent's
writable workspace, so an agent could in principle edit the evidence the
verifier replays. This directory holds a hardened `tests/` tree that reads a
pristine copy from `tests/fixtures/capture` instead. The one-line diff:

```diff
-    shutil.copytree(APP / "capture", root)
+    shutil.copytree(Path(__file__).parent / "fixtures" / "capture", root)
```

To evaluate with the hardened verifier, copy
`errata/oma-hard-19-forensic-compromise-reconstruction/tests/` over the task's
`tests/` before running. Report results produced that way as
`v2-hard (errata-1)` so they are not mixed with the published numbers.
