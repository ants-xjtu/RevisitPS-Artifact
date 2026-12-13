#!/usr/bin/env bash
# Host-side wrapper: reads data parsed in Docker; writes PDFs and PNGs.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLOT_ROOT="$(cd "$SCRIPT_DIR/../../plot" && pwd)"
RUN_ID=""; FAMILY=all
EXTRA_ARGS=()
while (($#)); do
    case "$1" in
        --run-id|--family)
            (($# >= 2)) || { echo "$1 requires a value" >&2; exit 1; }
            if [[ "$1" == --run-id ]]; then RUN_ID=$2; else FAMILY=$2; fi
            shift 2;;
        --ai-compact) EXTRA_ARGS+=(--ai-compact); shift;;
        -h|--help)
            echo 'Usage: bash artifact/plot_400g_buffer.sh --run-id ID [--family all|ai|hadoop|storage] [--ai-compact]'
            exit 0;;
        *) echo "Unknown option: $1" >&2; exit 1;;
    esac
done
[[ "$RUN_ID" =~ ^[A-Za-z0-9][A-Za-z0-9_.-]*$ ]] || { echo 'Invalid run ID' >&2; exit 1; }
[[ "$FAMILY" =~ ^(all|ai|hadoop|storage)$ ]] || { echo 'Invalid family' >&2; exit 1; }
cd "$PLOT_ROOT"
exec bazel run //main/plot_sample:plot_400g_buffer -- \
    --input-dir "$SCRIPT_DIR/results/400g-buffer/parsed/$RUN_ID" \
    --output-dir "$PLOT_ROOT/output/400g-buffer/$RUN_ID" --family "$FAMILY" "${EXTRA_ARGS[@]}"
