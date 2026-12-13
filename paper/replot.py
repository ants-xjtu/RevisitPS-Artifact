"""Render the main paper panels from saved measurements or parsed simulations."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "plot/main/plot_sample"
RESULTS = HERE.parent / "simulation/artifact/results"


def stage_run(run, data):
    """Map the simulator's experiment IDs to final paper inputs."""
    tables = data / "tables"
    tables.mkdir()
    for section, workload, numbers in [
        ("lossless", "datacenter", [4, 5, 6, 9]),
        ("lossless", "collective-communication", [7, 8, 10]),
        ("lossy", "datacenter", [11, 12]),
        ("lossy", "collective-communication", [13]),
        ("asymmetric", "datacenter", [14, 16]),
    ]:
        root = RESULTS / section / (workload + "-workloads") / "runs" / run
        for n in numbers:
            folder, = (root / "json").glob(f"fig{n:02}_*")
            if n in (7, 13):
                for source in folder.glob("JCT_*.json"):
                    group = "lossless" if n == 7 else (
                        "lossy-fat" if "fat_k8" in source.name else "lossy-leaf")
                    dest = data / "collectives" / group
                    dest.mkdir(parents=True, exist_ok=True)
                    (dest / source.name).symlink_to(source)
            else:
                (data / folder.name).symlink_to(folder)
        if section != "asymmetric":
            for f in (root / "tables").glob("tbl0[4-7]*"):
                (tables / f.name).symlink_to(f)
    (data / "buffer").symlink_to(RESULTS / "400g-buffer/parsed" / run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", help="Use a complete parsed simulation run for Figures 4–16")
    parser.add_argument("--output", type=Path, default=HERE / "output")
    parser.add_argument("--uncropped", action="store_true", help="Skip pdfcrop")
    args = parser.parse_args()
    if not args.uncropped and not shutil.which("pdfcrop"):
        parser.error("Install pdfcrop and Ghostscript or use --uncropped")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((HERE / "manifest.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        data = HERE / "data"
        first = 2
        if args.run_id:
            if Path(args.run_id).name != args.run_id or args.run_id == "..":
                parser.error("Expected a run ID, not a path")
            data = work / "inputs"
            data.mkdir()
            stage_run(args.run_id, data)
            first = 4
        subprocess.run([sys.executable, SCRIPTS / "restyle_paper_figures.py",
                        "--data-root", data, "--output-dir", work,
                        "--figures", *map(str, range(first, 14))], check=True)
        for script, src, dst, flags in [
            ("plot_asymmetric_compact.py", data, "fig14", []),
            ("plot_400g_buffer.py", data / "buffer", "buffer", ["--ai-compact"]),
        ]:
            subprocess.run([sys.executable, SCRIPTS / script, "--input-dir", src,
                            "--output-dir", work / dst, *flags], check=True)
        for panel in manifest["panels"]:
            if panel["figure"] < first:
                continue
            src, dst = work / panel["source"], output / panel["output"]
            if args.uncropped:
                shutil.copyfile(src, dst)
            else:
                box = " ".join(map(str, panel["bbox"]))
                subprocess.run(["pdfcrop", "--bbox", box, src, dst],
                               stdout=subprocess.DEVNULL, check=True)
        for n in range(4, 8):
            for ext in ("csv", "md"):
                table, = (data / "tables").glob(f"tbl{n:02}_*.{ext}")
                shutil.copyfile(table, output / table.name)
    print(f"Figures {first}–16 and Tables 4–7 in {output}")


if __name__ == "__main__":
    main()
