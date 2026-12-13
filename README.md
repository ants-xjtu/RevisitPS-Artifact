# RevisitPS

Code and measurements for **Revisiting Network Support for Packet-level Load-balancing in RoCE** (NSDI ’27).

This repository lets you compare packet spraying with direct data placement
and RTO+GBN against other load-balancing and recovery schemes. You can inspect
the paper's measurements, run the modified ns-3 simulator, or deploy the
experiments on an RDMA testbed.

## Recreate the published plots

On Linux with Python 3.12, run the following from a new checkout.

```bash
git clone --branch nsdi-27 https://github.com/ants-xjtu/RevisitPS-Artifact.git
cd RevisitPS-Artifact
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r paper/requirements.txt
python paper/replot.py --uncropped
```

Open `paper/output/` for the 27 PDF panels of Figures 2–16 and the CSV and
Markdown summaries of Tables 4–7. For the paper's exact margins, install
`pdfcrop` and Ghostscript and run `python paper/replot.py` without the flag.
The saved inputs require no simulator, Docker, Bazel or network hardware.

## Run experiments

| Goal | Start here | Requirements |
| --- | --- | --- |
| Map results to the paper and plot new runs | [Paper guide](paper/README.md) | Python and the packages above |
| Simulate lossless, lossy and asymmetric networks | [Simulation guide](simulation/README.md) | Linux and Docker |
| Explore buffer sizing at 400 Gbps | [Buffer sweep](simulation/artifact/README_400g_buffer.md) | Simulation environment |
| Run the RNIC and P4 experiments | [Testbed guide](testbed/README.md) | 16 hosts with ConnectX-6 Dx RNICs, two Tofino switches, Docker Compose and SSH |
| Develop individual experiment plots | [Plot workspace](plot/README.md) | Bazel 6.5.0 via Bazelisk |

The default scope follows Appendix A. Table 3 requires the wider workload,
topology and load matrix. That summary and the supplementary experiments
in the technical appendices are outside the default workflow.
