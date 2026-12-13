# Simulation Commands and Outputs

See the [simulation guide](../README.md) for Docker setup and commands to run,
parse, and plot all experiments. Commands below run from `simulation/`.

## Individual Workloads

| Experiment | Commands |
| --- | --- |
| Lossless datacenter | [Run, parse, and plot](lossless/datacenter-workloads/README.md) |
| Lossless collective communication | [Run, parse, and plot](lossless/collective-communication-workloads/README.md) |
| Lossy datacenter | [Run, parse, and plot](lossy/datacenter-workloads/README.md) |
| Lossy collective communication | [Run, parse, and plot](lossy/collective-communication-workloads/README.md) |
| Asymmetric datacenter | [Run, parse, and plot](asymmetric/datacenter-workloads/README.md) |
| Asymmetric collective communication | [Run, parse, and plot](asymmetric/collective-communication-workloads/README.md) |

## Output Files

The following names are internal experiment IDs. For final paper numbering,
see the [panel map](../../paper/README.md). Asymmetric IDs 14 and 16
supply Figure 14. Figures 15–16 use the [400 Gbps sweep](README_400g_buffer.md).

For the main experiment suite, use the result directory
`artifact/results/<section>/<workload>/runs/<run-id>/`.
The table lists the files within each directory; `*` matches the panel suffix.

| Section / workload | PDF files in `figures/` | Tables in `tables/` |
| --- | --- | --- |
| `lossless/datacenter-workloads` | `fig04*.pdf`, `fig05*.pdf`, `fig06*.pdf`, `fig09*.pdf` | `tbl04_lossless_avg_egress_queue.csv`, `tbl04_lossless_avg_egress_queue.md`, `tbl05_lossless_spine_pause_balance.csv`, `tbl05_lossless_spine_pause_balance.md` |
| `lossless/collective-communication-workloads` | `fig07*.pdf`, `fig08*.pdf`, `fig10*.pdf` | None |
| `lossy/datacenter-workloads` | `fig11*.pdf`, `fig12*.pdf` | `tbl06_lossy_packet_drops.csv`, `tbl06_lossy_packet_drops.md`, `tbl07_lossy_packet_drops.csv`, `tbl07_lossy_packet_drops.md` |
| `lossy/collective-communication-workloads` | `fig13*.pdf` | None |
| `asymmetric/datacenter-workloads` | `fig14*.pdf`, `fig15*.pdf`, `fig16*.pdf` | `tbl08_asym_spine_link_utilization.csv`, `tbl08_asym_spine_link_utilization.md` |
| `asymmetric/collective-communication-workloads` | `fig17*.pdf` | None |

The `parse` command produces the tables and the plotting inputs in `json/`.
The `plot` command produces the PDFs. For example:

```text
artifact/results/lossy/datacenter-workloads/runs/trial1/
  figures/fig12a_lossy_dcn_p99_fct_fattree_without_slow_start.pdf
  tables/tbl06_lossy_packet_drops.csv
  tables/tbl07_lossy_packet_drops.csv
  json/fig11_lossy_dcn_p99_fct_leafspine/
  json/fig12_lossy_dcn_p99_fct_fattree/
```

## Background Run

From a host terminal, with the simulation container already running:

```bash
docker exec -d revisitps-sim bash -c \
  'mkdir -p logs && exec ./artifact/run_artifact.sh --section all --stage run --run-id trial1 > logs/all-trial1.log 2>&1'

docker exec revisitps-sim ./artifact/run_artifact.sh \
  --section all --stage status --run-id trial1
```

Read the combined log at `simulation/logs/all-trial1.log` on the host.
Individual experiment logs remain under each result directory's `logs/`.
Enter the container with `docker exec -it revisitps-sim bash`.

## Host Parsing

Docker is optional for parsing. From `simulation/` on the host, install the
Python dependencies in a virtual environment:

```bash
python3 -m venv /tmp/revisitps-parse-venv
source /tmp/revisitps-parse-venv/bin/activate
python3 -m pip install numpy pandas

./artifact/run_artifact.sh --section all --stage parse --run-id trial1
```

The raw data must be readable and the result directories writable.

## Preview Commands

Print the main experiment workflow without running it:

```bash
./artifact/run_artifact.sh \
  --section all --stage all --run-id trial1 --dry-run
```
