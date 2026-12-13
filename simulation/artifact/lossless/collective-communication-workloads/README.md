# Lossless Collective-Communication Workloads

Complete the [simulation setup](../../../README.md#setup) first.

## Run and Parse

Inside the container, from `/artifact/simulation`:

```bash
./artifact/run_artifact.sh \
  --section lossless \
  --workload collective-communication-workloads \
  --stage run --run-id trial1

./artifact/lossless/collective-communication-workloads/parse_results.sh --run-id trial1
```

The lossless datacenter run with the same ID must also be completed before
parsing, because the incast figure uses results from both workloads.

## Plot

On the host, from `simulation/`:

```bash
./artifact/lossless/collective-communication-workloads/plot_results.sh --run-id trial1
```

## Results

All output paths below are relative to
`simulation/artifact/results/lossless/collective-communication-workloads/runs/trial1/`:

- `figures/`: `fig07*.pdf`, `fig08*.pdf`, and `fig10*.pdf`.
- `json/`: parsed data used by the figures.
- `logs/`: simulation logs.

See [progress and retries](../../../README.md#progress-and-retries) to check or
resume a run. Keep the section, workload, and run ID above when using those
commands.
