# Lossless Datacenter Workloads

Complete the [simulation setup](../../../README.md#setup) first.

## Run and Parse

Inside the container, from `/artifact/simulation`:

```bash
./artifact/run_artifact.sh \
  --section lossless \
  --workload datacenter-workloads \
  --stage run --run-id trial1

./artifact/lossless/datacenter-workloads/parse_results.sh --run-id trial1
```

## Plot

On the host, from `simulation/`:

```bash
./artifact/lossless/datacenter-workloads/plot_results.sh --run-id trial1
```

## Results

All output paths below are relative to
`simulation/artifact/results/lossless/datacenter-workloads/runs/trial1/`:

- `figures/`: `fig04*.pdf`, `fig05*.pdf`, `fig06*.pdf`, and `fig09*.pdf`.
- `tables/`: `tbl04_lossless_avg_egress_queue.csv`, `tbl04_lossless_avg_egress_queue.md`, `tbl05_lossless_spine_pause_balance.csv`, and `tbl05_lossless_spine_pause_balance.md`.
- `json/`: parsed data used by the figures and tables.
- `logs/`: simulation logs.

See [progress and retries](../../../README.md#progress-and-retries) to check or
resume a run. Keep the section, workload, and run ID above when using those
commands.
