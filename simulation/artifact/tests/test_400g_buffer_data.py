"""Check directory allocation and strict buffer-separated parser inputs."""
import csv
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

ARTIFACT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ARTIFACT / 'common'))
from config_directory import reserve_config_directory
from parse_400g_buffer import load_records, flow_size_boundaries, parse_fixed_size_fct
from run_manifest import FIELDS


class BufferDataTest(unittest.TestCase):
    def test_shared_byte_bins_and_boundary_membership(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            flow = root / 'flows.txt'
            flow.write_text('4\n0 1 3 100 2.0\n0 1 3 300 2.0\n'
                            '0 1 3 400 2.0\n0 1 3 600 2.0\n')
            bounds = flow_size_boundaries(flow, num_buckets=2)
            self.assertEqual(bounds, [300, 600])
            fct = root / 'fct.txt'
            fct.write_text('0 1 1 1 100 1 10 10\n0 1 1 1 300 1 30 10\n'
                           '0 1 1 1 400 1 20 10\n0 1 1 1 600 1 40 10\n')
            stats = parse_fixed_size_fct(fct, bounds)
            self.assertEqual(stats, dict(avg=[2, 3], p99=[3, 4], count=[2, 2]))
            # Different completion sets must not move the bin boundaries.
            fct.write_text('0 1 1 1 300 1 30 10\n0 1 1 1 600 1 40 10\n')
            self.assertEqual(parse_fixed_size_fct(fct, bounds)['count'], [1, 1])

    def test_atomic_directory_allocation(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch('config_directory.secrets.randbelow', side_effect=[1, 1, 2]):
                self.assertEqual(reserve_config_directory(directory), '1')
                self.assertEqual(reserve_config_directory(directory), '2')
            with ThreadPoolExecutor(max_workers=64) as pool:
                ids = list(pool.map(lambda _: reserve_config_directory(directory), range(128)))
            self.assertEqual(len(set(ids)), 128)
            self.assertTrue(all((Path(directory) / config).is_dir() for config in ids))

    def fixture(self, root):
        directory = root / 'artifact/results/400g-buffer/all/runs/test'
        directory.mkdir(parents=True)
        dry = subprocess.check_output(['bash', str(ARTIFACT / 'run_400g_buffer.sh'),
                                       '--run-id', 'test', '--dry-run'], text=True)
        rows, tasks = [], {}
        for line in dry.splitlines():
            if not line.startswith('COMMAND '):
                continue
            words = shlex.split(line)
            task = words[1]
            options = dict(zip(words[5::2], words[6::2]))
            recipe, topo, workload, group, algorithm, timeout = task.split('__')
            config = str(len(rows) + 1)
            rows.append(dict(task_id=task, recipe=recipe, paper_outputs='test',
                             config_id=config, topology=topo, workload=workload,
                             group_size=group[1:], algorithm=algorithm,
                             timeout_mode=timeout[1:], command=shlex.join(words[2:])))
            tasks[task] = dict(status='completed', config_id=config)
            raw = root / 'mix/output' / config
            raw.mkdir(parents=True)
            (raw / 'config.txt').write_text('BUFFER_SIZE ' + options['--buffer'] +
                '\nTOPOLOGY_FILE config/' + topo + '.txt\n')
        (directory / 'status.json').write_text(json.dumps(dict(tasks=tasks)))
        with (directory / 'manifest.csv').open('w') as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader(); writer.writerows(rows)
        return directory, tasks, rows

    def test_preserves_all_buffer_points(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            for family, expected in [('ai', 42), ('hadoop', 6), ('storage', 6)]:
                records = load_records(root, 'test', family)
                self.assertEqual(len(records), expected)
                self.assertEqual({r['buffer_mb_per_100gbps'] for r in records}, {0.32, 0.44, 1.92})

    def test_rejects_unfinished_and_mismatched_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, tasks, rows = self.fixture(root)
            first = rows[0]
            tasks[first['task_id']]['status'] = 'running'
            (source / 'status.json').write_text(json.dumps(dict(tasks=tasks)))
            with self.assertRaisesRegex(ValueError, 'not successfully completed'):
                load_records(root, 'test', 'hadoop')
            tasks[first['task_id']]['status'] = 'completed'
            (source / 'status.json').write_text(json.dumps(dict(tasks=tasks)))
            config = root / 'mix/output' / first['config_id'] / 'config.txt'
            config.write_text(config.read_text().replace('0.32', '1.92'))
            with self.assertRaisesRegex(ValueError, 'disagrees'):
                load_records(root, 'test', 'hadoop')


if __name__ == '__main__':
    unittest.main()
