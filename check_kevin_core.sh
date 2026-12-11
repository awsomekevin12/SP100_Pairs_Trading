#!/bin/sh
# Integrity check for the final-draft branch.
#
# final-draft starts from Kevin's branch `Kevin` at commit
#   64298656ec57cc6f24cfe13365b9ceebee2ff19a  (2026-12-11, "Add code, outputs, presentation and WRDS data for sharing")
# This is byte-identical to the ZIP Kevin shared (SP100_Pairs_Trading-Kevin.zip, 151 files).
#
# Kevin's implementation is the foundation of the final project: his engine, parameters,
# data pipeline, data and saved results must not change. This script fails if any of them
# differs from the starting commit, whether committed or still uncommitted.
#
# Usage (from the repository root):   sh check_kevin_core.sh

START=64298656ec57cc6f24cfe13365b9ceebee2ff19a
PROTECTED="src run_backtest.py spec.md data outputs \
.scratch/run_friendly_and_cross_experiments.py .scratch/pull_friendly_wrds.py .scratch/check_caps_and_nvcr.py"

changed=$(git diff --name-only "$START" -- $PROTECTED; git ls-files --others --exclude-standard -- $PROTECTED)
if [ -z "$changed" ]; then
    echo "OK: Kevin's code, data and results are identical to $START"
else
    echo "CHANGED since $START:"
    echo "$changed" | sort -u
    exit 1
fi
