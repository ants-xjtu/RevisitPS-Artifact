# Lossy Collective-Communication Workloads

Complete the [simulation setup](../../../README.md#setup) first.

## Run and Parse

Inside the container, from `/artifact/simulation`:

```bash
./artifact/run_artifact.sh \
  --section lossy \
  --workload collective-communication-workloads \
  --stage run --run-id trial1

./artifact/lossy/collective-communication-workloads/parse_results.sh --run-id trial1
```

## Plot

On the host, from `simulation/`:

```bash
./artifact/lossy/collective-communication-workloads/plot_results.sh --run-id trial1
```

## Results

All output paths below are relative to
`simulation/artifact/results/lossy/collective-communication-workloads/runs/trial1/`:

- `figures/`: `fig13*.pdf`.
- `json/`: parsed data used by the figures.
- `logs/`: simulation logs.

See [progress and retries](../../../README.md#progress-and-retries) to check or
resume a run. Keep the section, workload, and run ID above when using those
commands.
