#!/usr/bin/env bash
set -euo pipefail
python /tests/cli.py
go test -buildvcs=false -count=1 -v -timeout=90s -overlay=/tests/overlay.json ./pkg/query -run '^(TestSeparateSourceScore|TestSourceQueryBuilderExactMatchSortsByRepoOrder|TestSourceQueryBuilderSamePkgNameAcrossRepos|TestSourceQueryBuilderTieDoesNotSeparateSources|TestMixedScoreHistory)'
