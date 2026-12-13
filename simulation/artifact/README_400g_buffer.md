# 400 Gbps buffer sensitivity (Figures 15–16)

Run these commands inside the [simulation container](../README.md#setup)
from `/artifact/simulation`. Use the same run ID as the other simulation groups
when rendering the full paper.

```bash
bash artifact/run_400g_buffer.sh --run-id paper1 --dry-run
bash artifact/run_400g_buffer.sh --run-id paper1 --jobs 4
bash artifact/run_400g_buffer.sh --run-id paper1 --stage status
python3 artifact/common/parse_400g_buffer.py --run-id paper1
```

Use `--resume` on the run command to retry unfinished tasks. Select one
family with `--family hadoop`, `storage` or `ai` on both run and parse commands.

All 54 configurations use AR, RTO+GBN and DCQCN. Each workload runs on both
lossless and lossy fabrics with 0.32, 0.44 and 1.92 MB of buffer per 100 Gbps.
The simulator scales these values by aggregate port bandwidth.

| Family | Topology | Workload | Runs |
| --- | --- | --- | --- |
| hadoop | Leaf-spine | Hadoop, 80% load | 6 |
| storage | Fat-tree, k=8 | AliStorage, 80% load | 6 |
| ai | Fat-tree, k=8 | Alltoall and RingAllreduce at 8 ranks, AlltoallV at 8–128 ranks | 42 |

The parser checks the completed configurations and writes CSV and JSON
to `artifact/results/400g-buffer/parsed/paper1/`. It computes mean and P99
slowdown with shared flow-size boundaries and normalizes collective times
by ideal completion time. Figure 15 uses the P99 panels.

For just this sweep, run on the host from the repository root with the
[plot dependencies](../../README.md) installed.

```bash
python plot/main/plot_sample/plot_400g_buffer.py --ai-compact \
  --input-dir simulation/artifact/results/400g-buffer/parsed/paper1 \
  --output-dir plot/output/buffer
```
