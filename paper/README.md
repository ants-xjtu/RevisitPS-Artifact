# Reproducing the NSDI ’27 results

Run commands from the repository root. The [quick start](../README.md)
uses saved inputs and does not launch experiments. The renderer recomputes
plots from measurements and copies the four precomputed table summaries.
It does not extract any values from the paper PDFs.

| Paper | Inputs under `paper/data/` | Measurement |
| --- | --- | --- |
| 2–3 | `testbed/` | Normalized tail FCT and mean collective completion time on RNICs |
| 4–6 | `fig04_*` to `fig06_*` | Lossless FCT, reordering and PFC duration |
| 7, 13 | `collectives/` | 400 Gbps collective runs by fabric and topology |
| 8–9 | `fig08_*`, `fig09_*` | Incast degree and queue size at PFC events |
| 10 | `fig10_*` | Spine queue time series |
| 11–12 | `fig11_*`, `fig12_*` | Lossy FCT with different recovery policies |
| 14(a,b) | `fig14_asym_dcn_fct/`, `fig16_asym_packet_trim_rto/` | S3 bandwidth asymmetry, including trimming |
| 15–16 | `buffer/` | 400 Gbps buffer sweep for datacenter and collective workloads |
| Tables 4–7 | `tables/` | Egress queues, pause balance and packet drops |

Figure 1 is a topology diagram. The simulator uses experiment IDs that
predate the final figure numbering. Use [manifest.json](manifest.json)
to look up panel filenames and crop boxes. Figures 8–9 store sorted
value/count pairs for the plotted event fields. The renderer expands the
counts before computing the empirical CDF. Figure 9 uses gzip to reduce
download size. Raw event order is unnecessary for these distributions.
The snapshot combines testbed measurements, the main simulation runs,
a separate collective batch for Figures 7 and 13, and the buffer sweep.
Independent runs can vary with traffic samples and hardware.

## Plot a new simulation run

Complete [simulation setup](../simulation/README.md#setup) first. With the
container running and the Python environment activated, choose a fresh ID.
Adjust both concurrency limits to the host's CPU and memory capacity.

```bash
docker exec -e REVISITPS_JOBS=4 revisitps-sim ./artifact/run_artifact.sh --section all --stage run --run-id paper1
docker exec revisitps-sim ./artifact/run_artifact.sh --section all --stage parse --run-id paper1
docker exec revisitps-sim bash artifact/run_400g_buffer.sh --run-id paper1 --jobs 4
docker exec revisitps-sim python3 artifact/common/parse_400g_buffer.py --run-id paper1
python paper/replot.py --run-id paper1 --uncropped --output paper/output/paper1
```

The parse stages regenerate table summaries and plotting inputs. The last
command reads only that run for Figures 4–16 and Tables 4–7. It requires
both batches and never substitutes saved results for missing simulations.
The standard suite also generates supplemental asymmetric diagnostics.
Use [the testbed workflow](../testbed/README.md) for fresh Figures 2 and 3.
Raw ns-3 output is under `simulation/mix/output/`. Keep it until parsing
succeeds. Parsed groups live under `simulation/artifact/results/`.

For exact cropping on Ubuntu, install `texlive-extra-utils` and
`ghostscript`. Cropping changes the margins only.
