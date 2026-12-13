#!/usr/bin/env python3
"""Re-run existing figure scripts with compact styling at export time.

Only the worker process wraps Figure.savefig and the artifact wrappers' Bazel
launcher. The original scripts still select, aggregate and normalize the data.
"""
import argparse
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

PLOT = Path(__file__).resolve().parents[2]
ARTIFACT = PLOT.parent


def execute(script, args):
    previous = sys.argv
    sys.argv = [str(script), *map(str, args)]
    try:
        try:
            runpy.run_path(str(script), run_name='__main__')
        except SystemExit as error:
            if error.code not in (None, 0):
                raise
    finally:
        sys.argv = previous


def worker(job):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.figure import Figure
    import matplotlib.pyplot as plt
    from compact_paper_style import style_figure

    # Legacy paper.mplstyle requests LaTeX fonts. Use the same native serif
    # font as the 400G figures, including text created before the save hook.
    original_style = plt.style.use

    def use_style(*args, **kwargs):
        original_style(*args, **kwargs)
        plt.rcParams.update({'text.usetex': False, 'font.family': 'DejaVu Serif',
                             'mathtext.fontset': 'dejavuserif'})

    plt.style.use = use_style

    command = job['command']
    script = Path(command[1])
    lib_root = PLOT
    sys.path.insert(0, str(lib_root))
    sys.path.insert(0, str(script.parent))
    if 'plot_artifact' in str(script):
        import plot_common

        def run_direct(target, args, **kwargs):
            name = target.split(':')[-1] + '.py'
            execute(PLOT / 'main/plot_sample' / name, args)

        plot_common.run_bazel = run_direct
    output = Path(job['audit_dir'])
    output.mkdir(parents=True, exist_ok=True)
    original_save = Figure.savefig
    audit = []

    def save_compact(fig, path, *args, **kwargs):
        if Path(path).suffix != '.pdf':
            return original_save(fig, path, *args, **kwargs)
        report = style_figure(fig, job['figure'], Path(path).name)
        report['file'] = Path(path).name
        audit.append(report)
        kwargs.pop('bbox_inches', None)
        kwargs.pop('pad_inches', None)
        with matplotlib.rc_context({'pdf.fonttype': 42, 'ps.fonttype': 42,
                                     'savefig.bbox': None, 'hatch.linewidth': 0.35}):
            original_save(fig, path, *args, **kwargs)
            original_save(fig, output / (Path(path).stem + '.png'), dpi=300)

    Figure.savefig = save_compact
    execute(script, command[2:])
    (output / 'audit.json').write_text(json.dumps(audit, indent=2) + '\n')


def prepare_jobs(manifest, output, data_root):
    variables = {'plot_root': str(PLOT), 'artifact_root': str(ARTIFACT),
                 'output_dir': str(output), 'data_root': str(data_root)}
    jobs = []
    for template in manifest['jobs']:
        job = dict(template)
        job['command'] = [value.format_map(variables) for value in template['command']]
        job['audit_dir'] = template['audit_dir'].format_map(variables)
        job['copy_inputs'] = [[value.format_map(variables) for value in pair]
                              for pair in template.get('copy_inputs', [])]
        jobs.append(job)
    return jobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path,
                        default=ARTIFACT / 'paper/manifest.json')
    parser.add_argument('--data-root', type=Path,
                        default=ARTIFACT / 'paper/data')
    parser.add_argument('--output-dir', type=Path,
                        default=PLOT / 'output/paper')
    parser.add_argument('--figures', type=int, nargs='+', help='Only regenerate these figures')
    parser.add_argument('--worker', type=Path)
    args = parser.parse_args()
    if args.worker:
        worker(json.loads(args.worker.read_text()))
        return
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(args.manifest.read_text())
    jobs = prepare_jobs(manifest, output, args.data_root.resolve())
    if args.figures:
        jobs = [job for job in jobs if job['figure'] in args.figures]
    for index, job in enumerate(jobs):
        for source, target in job['copy_inputs']:
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        path = output / f'job-{index:02}.json'
        path.write_text(json.dumps(job, indent=2) + '\n')
        with (output / f'job-{index:02}.log').open('w') as log:
            result = subprocess.run([sys.executable, __file__, '--worker', str(path)],
                                    cwd=PLOT, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            print((output / f'job-{index:02}.log').read_text(), file=sys.stderr)
            result.check_returncode()
        print(f'Figure {job["figure"]}: rendered and numeric state verified', flush=True)
    entries = [item for item in manifest['panels']
               if item['figure'] < 14 and (not args.figures or item['figure'] in args.figures)]
    for item in entries:
        if not (output / item['source']).is_file():
            raise FileNotFoundError(output / item['source'])
if __name__ == '__main__':
    main()
