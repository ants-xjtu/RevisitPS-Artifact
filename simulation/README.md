# RevisitPS Simulation Artifact

This guide covers the lossless, lossy, and asymmetric simulation experiments,
including datacenter and collective-communication workloads.

## Setup

Use a Linux host with Docker, Python 3, and Bazel 6.5.0. Install Bazelisk using
the [plotting guide](../plot/README.md#bazel-setup). No RDMA hardware is required.

Run the following commands **on the host, from the repository root**:

```bash
docker build -t revisitps-sim:artifact -f simulation/Dockerfile simulation
docker run -dit --name revisitps-sim \
  --user "$(id -u):$(id -g)" \
  --env HOME=/tmp \
  -v "$(pwd)":/artifact \
  -w /artifact/simulation \
  revisitps-sim:artifact bash

docker exec revisitps-sim ./waf configure --build-profile=optimized
docker exec revisitps-sim ./waf
```

Reuse this container for the commands below.

## Reproduce the paper

Follow the [paper guide](../paper/README.md) for the complete workflow,
including the 400 Gbps buffer sweep. Set `-e REVISITPS_JOBS=4` on Docker
exec commands for the run stage to limit simulation concurrency.

## Run All Experiments

Run all six workload groups with one command:

```bash
docker exec revisitps-sim ./artifact/run_artifact.sh \
  --section all --stage run --run-id trial1
```

This runs lossless, lossy, and asymmetric experiments. Each section includes
datacenter and collective-communication workloads. The command waits for them
to finish. Continue with [Parse and Plot](#parse-and-plot) when the run completes.

## Run by Group

Use these commands as alternatives to the full run above.

### Lossless

Datacenter experiments measure flow completion time (FCT), packet reordering,
PFC pauses, and queue occupancy. Collective experiments measure collective
completion time (CCT), incast degree, and spine queue time series.

```bash
docker exec revisitps-sim ./artifact/run_artifact.sh \
  --section lossless --stage run --run-id trial1
```

### Lossy

Datacenter experiments compare FCT and packet drops across recovery settings
in leaf-spine and fat-tree networks. Collective experiments measure CCT,
including high-incast workloads.

```bash
docker exec revisitps-sim ./artifact/run_artifact.sh \
  --section lossy --stage run --run-id trial1
```

### Asymmetric

Experiments cover link failures and unequal link bandwidth. Results include
datacenter FCT, reordering, retransmissions, packet trimming, link utilization,
and collective CCT.

```bash
docker exec revisitps-sim ./artifact/run_artifact.sh \
  --section asymmetric --stage run --run-id trial1
```

### Select One Workload

Each section command above runs both workload families. To run just one, add
`--workload datacenter-workloads` or
`--workload collective-communication-workloads`. For example:

```bash
docker exec revisitps-sim ./artifact/run_artifact.sh \
  --section lossy --workload datacenter-workloads \
  --stage run --run-id trial1
```

Commands for each individual workload:

| Section | Datacenter workloads | Collective-communication workloads |
| --- | --- | --- |
| Lossless | [Commands](artifact/lossless/datacenter-workloads/README.md) | [Commands](artifact/lossless/collective-communication-workloads/README.md) |
| Lossy | [Commands](artifact/lossy/datacenter-workloads/README.md) | [Commands](artifact/lossy/collective-communication-workloads/README.md) |
| Asymmetric | [Commands](artifact/asymmetric/datacenter-workloads/README.md) | [Commands](artifact/asymmetric/collective-communication-workloads/README.md) |

Lossless collective parsing also requires a completed lossless datacenter run
with the same run ID.

## Parse and Plot

After the full run completes, parse its results:

```bash
docker exec revisitps-sim ./artifact/run_artifact.sh \
  --section all --stage parse --run-id trial1
```

Then generate figures on the host, from the repository root:

```bash
(cd simulation && ./artifact/run_artifact.sh \
  --section all --stage plot --run-id trial1)
```

For a group run, replace `--section all` with the section you ran, and include
the same `--workload` selection if used. Keep the same run ID for all stages;
use a new ID for another reproduction.

## Results

All paths in this table are relative to `simulation/`.
The IDs below are experiment filenames. For asymmetric workloads, IDs 14 and 16 supply Figure 14(a,b). IDs 15, 17 and tbl08 are additional diagnostics. Paper Figures 15 and 16 use the separate [buffer sweep](artifact/README_400g_buffer.md).

| Experiment | Result directory | Figures | Tables |
| --- | --- | --- | --- |
| Lossless datacenter | `artifact/results/lossless/datacenter-workloads/runs/trial1/` | 4, 5, 6, 9 | 4, 5 |
| Lossless collective | `artifact/results/lossless/collective-communication-workloads/runs/trial1/` | 7, 8, 10 | None |
| Lossy datacenter | `artifact/results/lossy/datacenter-workloads/runs/trial1/` | 11, 12 | 6, 7 |
| Lossy collective | `artifact/results/lossy/collective-communication-workloads/runs/trial1/` | 13 | None |
| Asymmetric datacenter | `artifact/results/asymmetric/datacenter-workloads/runs/trial1/` | 14, 15, 16 | 8 |
| Asymmetric collective | `artifact/results/asymmetric/collective-communication-workloads/runs/trial1/` | 17 | None |

Each result directory contains:

- `figures/`: PDF figures generated by `plot`.
- `tables/`: CSV and Markdown tables generated by `parse`, for datacenter workloads.
- `json/`: parsed data used for plotting.
- `logs/`: simulation logs.

For example, the lossless datacenter PDFs are in
`simulation/artifact/results/lossless/datacenter-workloads/runs/trial1/figures/`.
See the [output file list](artifact/README.md#output-files) for the filenames.

Raw simulation data is under `simulation/mix/output/<config-id>/`.
Keep it together with the run directories if you need to parse again.

## Progress and Retries

Check progress from another host terminal:

```bash
docker exec revisitps-sim ./artifact/run_artifact.sh \
  --section all --stage status --run-id trial1
```

Wait for every selected workload to report `state=completed` before parsing.
To retry failed or missing experiments:

```bash
docker exec revisitps-sim ./artifact/run_artifact.sh \
  --section all --stage run --run-id trial1 --resume
```

For a group run, use its original section and workload selection.
See additional commands for [background execution](artifact/README.md#background-run)
and [parsing on the host](artifact/README.md#host-parsing).

## Credits

This simulator is based on ConWeave and the RDMA models from Alibaba HPCC and
ns3-tlt-rdma-public. See [LICENSE](LICENSE).
