#!/usr/bin/env python3
"""Run only the four 400G collective panels in data/findings.tex."""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import replace
from pathlib import Path

from run_paper_matrix import load_tasks, print_command, run_tasks


class AdoptedProcess:
    """Monitor an existing run.py without restarting its simulator."""
    def __init__(self, pid, log):
        self.pid, self.log = pid, log

    def poll(self):
        proc = Path('/proc') / str(self.pid) / 'stat'
        if self.pid and proc.exists():
            try:
                if proc.read_text().rsplit(')', 1)[1].split()[0] != 'Z':
                    return None
            except FileNotFoundError:
                pass
        text = self.log.read_text(errors='replace')
        return 0 if '============== Done ==============' in text and 'Traceback' not in text else 1

    def wait(self):
        while self.poll() is None:
            time.sleep(1)
        return self.poll()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results-dir', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=64)
    parser.add_argument('--adopt', type=Path, help='task ID to existing run.py PID map')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    selected = []
    for task in load_tasks(set(), {'figure7', 'figure13'}):
        if task.recipe.startswith('f13') and task.group_size >= 32:
            # The main-text high-incast lossy panel uses fat-tree and only
            # ECMP, ConWeave, and AR (including trim/rate-reduction variants).
            if task.algorithm not in {'ECMP', 'ConWeave', 'AR'}:
                continue
            command = list(task.command)
            command[command.index('--topo') + 1] = 'fat_k8_400G_OS1'
            command[command.index('--windowSize') + 1] = '606000'
            task = replace(task, topology='fat_k8_400G_OS1', command=tuple(command))
        selected.append(task)
    if args.dry_run:
        for task in selected:
            print_command(task)
        print('TOTAL_COMMANDS', len(selected))
    else:
        adopted = json.loads(args.adopt.read_text()) if args.adopt else {}
        run_tasks(selected, args.jobs, False, args.results_dir.resolve(), adopted)


if __name__ == '__main__':
    main()
