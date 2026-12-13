#!/usr/bin/env bash
# Three buffer-comparison summary figures, not the fixed-buffer AI LB matrix.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NS3_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
source "${SCRIPT_DIR}/common/run_tracking.sh"

RUN_ID=""; JOBS=64; FAMILY=all; STAGE=run; DRY_RUN=0; RESUME=0
usage() {
    cat <<'EOF'
Usage: bash artifact/run_400g_buffer.sh --run-id ID [options]
  --family all|hadoop|storage|ai  Default: all (54 configurations)
  --jobs N                      Concurrent run.py limit; default: 64
  --stage run|status             Default: run
  --resume                      Skip completed/running tasks; retry failed/missing
  --dry-run                     Print exact commands without building or running

400Gbps, AR+RTO+GBN, DCQCN, buffer=0.32/0.44/1.92 MB per 100Gbps.
Hadoop: leaf-spine, 80% load, lossless/lossy (6 configurations).
AliStorage: fat-tree k=8, 80% load, lossless/lossy (6 configurations).
AI: fat-tree, A2A/AllReduce g8, A2Av g8/16/32/64/128 (42 configurations).
Run inside the simulation Docker container. No simulations start in dry-run.
EOF
}
die() { echo "ERROR: $*" >&2; exit 1; }
while (($#)); do
    case "$1" in
        --run-id|--jobs|--family|--stage)
            (($# >= 2)) || die "$1 requires a value"
            case "$1" in
                --run-id) RUN_ID="$2";; --jobs) JOBS="$2";;
                --family) FAMILY="$2";; --stage) STAGE="$2";;
            esac
            shift 2;;
        --resume) RESUME=1; shift;;
        --dry-run) DRY_RUN=1; shift;;
        -h|--help) usage; exit 0;;
        *) die "unknown option: $1";;
    esac
done
[[ "$RUN_ID" =~ ^[A-Za-z0-9][A-Za-z0-9_.-]*$ ]] || die "provide a valid --run-id"
[[ "$JOBS" =~ ^[1-9][0-9]*$ ]] || die "--jobs must be positive"
[[ "$FAMILY" =~ ^(all|hadoop|storage|ai)$ ]] || die "invalid family"
[[ "$STAGE" =~ ^(run|status)$ ]] || die "invalid stage"
export ARTIFACT_RUN_DIR="${SCRIPT_DIR}/results/400g-buffer/${FAMILY}/runs/${RUN_ID}"
export ARTIFACT_RESUME="$RESUME"
HISTORY_FILE="$ARTIFACT_RUN_DIR/history/all.history"
MANIFEST_FILE="$ARTIFACT_RUN_DIR/manifest.csv"
if [[ "$STAGE" == status ]]; then
    exec python3 "$ARTIFACT_STATUS_TOOL" show --run-dir "$ARTIFACT_RUN_DIR"
fi
case "$FAMILY" in all) EXPECTED=54;; ai) EXPECTED=42;; *) EXPECTED=6;; esac
cd "$NS3_ROOT"
if (( ! DRY_RUN )); then
    mkdir -p "$ARTIFACT_RUN_DIR"
    exec 8>"$ARTIFACT_RUN_DIR/.driver.lock"
    flock -n 8 || die "a driver is already running for this run ID"
    artifact_tracking_init 400g-buffer "$FAMILY" "$EXPECTED"
    artifact_result_files_init "$HISTORY_FILE" "$MANIFEST_FILE"
    artifact_prepare_simulator "$NS3_ROOT"
fi

SUBMITTED=0
submit() {
    local family=$1 topo=$2 cdf=$3 group=$4 load=$5 win=$6 buf=$7 fabric=$8
    local pfc=0 irn=1 timeout=2 rtoh=320 rtol=100
    if [[ "$fabric" == lossless ]]; then
        pfc=1; irn=0; timeout=0; rtoh=4000; rtol=4000
        # Match the DCN buffer-sweep recovery settings in autorun_400.sh.
        [[ "$family" == ai ]] || timeout=2
        if [[ "$family" == storage ]]; then rtoh=3000; rtol=3000; fi
    fi
    local recipe="buffer400_${family}_${fabric}_buf${buf//./p}"
    local task="${recipe}__${topo}__${cdf}__g${group}__AR__t${timeout}"
    local command=(python3 -u run.py --cc dcqcn --lb adaptive --armode ar
        --bw 400 --topo "$topo" --buffer "$buf" --pfc "$pfc" --irn "$irn"
        --timeout_slowstart_mode "$timeout" --rto_high "$rtoh" --rto_low "$rtol"
        --windowSize "$win" --simul_time 0.02 --netload "$load" --cdf "$cdf"
        --error_rate 0.0 --flowgen_mode src)
    if [[ "$family" == ai ]]; then command+=(--ai_nodes_per_group "$group"); fi
    if [[ "$cdf" == AlltoallV ]]; then command+=(--netload_pattern zipfian_incast); fi
    SUBMITTED=$((SUBMITTED + 1))
    if ((DRY_RUN)); then
        printf 'COMMAND %s ' "$task"; printf '%q ' "${command[@]}"; printf '\n'
        return
    fi
    if ((RESUME)) && python3 "$ARTIFACT_STATUS_TOOL" task-skippable \
        --run-dir "$ARTIFACT_RUN_DIR" --task-id "$task"; then
        printf 'Skip running/completed task: %s\n' "$task"
        return
    fi
    # Count this driver's live wrappers as well as simulator processes so
    # traffic generation cannot oversubscribe the selected limit.
    while true; do
        local live global
        live=$(jobs -pr | wc -l)
        global=$(pgrep -fc -- 'build/scratch/network-load-balance' || true)
        if ((live < JOBS && global < JOBS)); then break; fi
        sleep 0.5
    done
    echo "Submit: $task"
    artifact_run_background "$task" "$ARTIFACT_RUN_DIR/logs/${task}.log" \
        artifact_run_command "$MANIFEST_FILE" "$task" "$recipe" \
        "buffer400_${family}" "$topo" "$cdf" "$group" AR "$timeout" "${command[@]}"
}

for buf in 0.32 0.44 1.92; do
    for fabric in lossless lossy; do
        if [[ "$FAMILY" == all || "$FAMILY" == hadoop ]]; then
            submit hadoop leaf_spine_L8_S16_400G_OS1 FbHdp2015 1 80 404000 "$buf" "$fabric"
        fi
        if [[ "$FAMILY" == all || "$FAMILY" == storage ]]; then
            submit storage fat_k8_400G_OS1 AliStorage2019 1 80 606000 "$buf" "$fabric"
        fi
        if [[ "$FAMILY" == all || "$FAMILY" == ai ]]; then
            submit ai fat_k8_400G_OS1 Alltoall 8 22469485 606000 "$buf" "$fabric"
            submit ai fat_k8_400G_OS1 RingAllreduce 8 11234742 1024000 "$buf" "$fabric"
            for group in 8 16 32 64 128; do
                submit ai fat_k8_400G_OS1 AlltoallV "$group" 157286400 606000 "$buf" "$fabric"
            done
        fi
    done
done
[[ "$SUBMITTED" == "$EXPECTED" ]] || die "unexpected matrix size: $SUBMITTED"
if ((DRY_RUN)); then echo "TOTAL_COMMANDS $SUBMITTED"; exit 0; fi
failed=0
artifact_wait_for_tasks || failed=1
artifact_tracking_finalize || failed=1
echo "Results: $ARTIFACT_RUN_DIR"
exit "$failed"
