# Lossy Datacenter Workloads

Complete the [simulation setup](../../../README.md#setup) first.

## Run and Parse

Inside the container, from `/artifact/simulation`:

```bash
./artifact/run_artifact.sh \
  --section lossy \
  --workload datacenter-workloads \
  --stage run --run-id trial1

./artifact/lossy/datacenter-workloads/parse_results.sh --run-id trial1
```

## Plot

On the host, from `simulation/`:

```bash
./artifact/lossy/datacenter-workloads/plot_results.sh --run-id trial1
```

## Results

All output paths below are relative to
`simulation/artifact/results/lossy/datacenter-workloads/runs/trial1/`:

- `figures/`: `fig11*.pdf` and `fig12*.pdf`.
- `tables/`: `tbl06_lossy_packet_drops.csv`, `tbl06_lossy_packet_drops.md`, `tbl07_lossy_packet_drops.csv`, and `tbl07_lossy_packet_drops.md`.
- `json/`: parsed data used by the figures and tables.
- `logs/`: simulation logs.

See [progress and retries](../../../README.md#progress-and-retries) to check or
resume a run. Keep the section, workload, and run ID above when using those
commands.
