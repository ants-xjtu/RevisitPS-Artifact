# Asymmetric Datacenter Workloads

Complete the [simulation setup](../../../README.md#setup) first.

## Run and Parse

Inside the container, from `/artifact/simulation`:

```bash
./artifact/run_artifact.sh \
  --section asymmetric \
  --workload datacenter-workloads \
  --stage run --run-id trial1

./artifact/asymmetric/datacenter-workloads/parse_results.sh --run-id trial1
```

## Plot

On the host, from `simulation/`:

```bash
./artifact/asymmetric/datacenter-workloads/plot_results.sh --run-id trial1
```

## Results

All output paths below are relative to
`simulation/artifact/results/asymmetric/datacenter-workloads/runs/trial1/`:

- `figures/`: `fig14*.pdf`, `fig15*.pdf`, and `fig16*.pdf`.
- `tables/`: `tbl08_asym_spine_link_utilization.csv` and `tbl08_asym_spine_link_utilization.md`.
- `json/`: parsed data used by the figures and tables.
- `logs/`: simulation logs.

See [progress and retries](../../../README.md#progress-and-retries) to check or
resume a run. Keep the section, workload, and run ID above when using those
commands.
