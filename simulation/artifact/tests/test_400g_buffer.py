"""Validate the new section's experiment scope without starting simulations."""
import collections
import csv
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'run_400g_buffer.sh'


def commands(family='all'):
    result = subprocess.run(
        ['bash', str(SCRIPT), '--run-id', 'matrix-test', '--family', family,
         '--dry-run'], check=True, text=True, capture_output=True)
    tasks = {}
    for line in result.stdout.splitlines():
        if not line.startswith('COMMAND '):
            continue
        parts = shlex.split(line)
        task_id = parts[1]
        assert task_id not in tasks
        # COMMAND <task> python3 -u run.py <option/value pairs>
        tasks[task_id] = dict(zip(parts[5::2], parts[6::2]))
    return tasks


class BufferMatrixTest(unittest.TestCase):
    def test_exact_scope(self):
        tasks = commands()
        self.assertEqual(len(tasks), 54)
        pairs = collections.Counter((c['--topo'], c['--cdf']) for c in tasks.values())
        self.assertEqual(pairs, {
            ('leaf_spine_L8_S16_400G_OS1', 'FbHdp2015'): 6,
            ('fat_k8_400G_OS1', 'AliStorage2019'): 6,
            ('fat_k8_400G_OS1', 'Alltoall'): 6,
            ('fat_k8_400G_OS1', 'RingAllreduce'): 6,
            ('fat_k8_400G_OS1', 'AlltoallV'): 30,
        })
        self.assertEqual(collections.Counter(c['--buffer'] for c in tasks.values()),
                         {'0.32': 18, '0.44': 18, '1.92': 18})
        for c in tasks.values():
            for flag, value in {'--bw': '400', '--lb': 'adaptive', '--cc': 'dcqcn',
                                '--armode': 'ar', '--error_rate': '0.0',
                                '--simul_time': '0.02'}.items():
                self.assertEqual(c[flag], value)
            self.assertEqual(c['--irn'], '0' if c['--pfc'] == '1' else '1')

    def test_collective_sizes_and_windows(self):
        for c in commands('ai').values():
            group = int(c['--ai_nodes_per_group'])
            workload = c['--cdf']
            if workload == 'AlltoallV':
                self.assertIn(group, [8, 16, 32, 64, 128])
                self.assertEqual(c['--netload'], '157286400')
                self.assertEqual(c['--netload_pattern'], 'zipfian_incast')
            else:
                self.assertEqual(group, 8)
                divisor = 7 if workload == 'Alltoall' else 14
                self.assertEqual(int(c['--netload']), 157286400 // divisor)
            self.assertEqual(c['--windowSize'],
                             '1024000' if workload == 'RingAllreduce' else '606000')

    def test_selections_partition_matrix(self):
        subsets = [commands(f) for f in ['hadoop', 'storage', 'ai']]
        self.assertEqual([len(s) for s in subsets], [6, 6, 42])
        self.assertEqual(set(commands()), set().union(*subsets))

    def test_invalid_arguments(self):
        for args in [['--jobs', '0'], ['--family', 'other'], ['--run-id', '../bad']]:
            result = subprocess.run(['bash', str(SCRIPT), '--run-id', 'test',
                                     '--dry-run'] + args, capture_output=True)
            self.assertNotEqual(result.returncode, 0)

    def test_scheduler_and_resume_with_fake_simulator(self):
        # Exercise the real status/manifest/scheduling path without ns-3.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / 'artifact'
            common = artifact / 'common'
            common.mkdir(parents=True)
            shutil.copyfile(SCRIPT, artifact / SCRIPT.name)
            for name in ['run_tracking.sh', 'run_status.py', 'run_manifest.py']:
                shutil.copyfile(SCRIPT.parent / 'common' / name, common / name)
            (root / 'waf').write_text('#!/bin/sh\nexit 0\n')
            (root / 'waf').chmod(0o755)
            (root / 'run.py').write_text('''import fcntl, json, os, time
from pathlib import Path
from artifact.common.run_manifest import append_runtime_manifest
def counter(delta):
    with open('counter.json', 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        text = f.read()
        d = json.loads(text) if text else {'active': 0, 'peak': 0, 'started': 0}
        d['active'] += delta
        d['started'] += int(delta > 0)
        d['peak'] = max(d['peak'], d['active'])
        f.seek(0); f.truncate(); json.dump(d, f)
config_id = str(os.getpid())
counter(1)
append_runtime_manifest(config_id)
with open(os.environ['ARTIFACT_HISTORY_FILE'], 'a') as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    f.write('test,' + config_id + ',stub\\n')
print('Config filename:' + str(Path.cwd() / 'mix/output' / config_id / 'config.txt'))
time.sleep(0.2)
counter(-1)
print('============== Done ==============')
''')
            command = ['bash', str(artifact / SCRIPT.name), '--run-id', 'smoke',
                       '--family', 'hadoop', '--jobs', '2']
            subprocess.run(command, check=True, capture_output=True, text=True,
                           timeout=30)
            result = artifact / 'results/400g-buffer/hadoop/runs/smoke'
            status = json.loads((result / 'status.json').read_text())
            self.assertEqual(status['summary']['completed'], 6)
            self.assertEqual(status['summary']['failed'], 0)
            with (result / 'manifest.csv').open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 6)
            counts = json.loads((root / 'counter.json').read_text())
            self.assertEqual(counts, {'active': 0, 'peak': 2, 'started': 6})
            subprocess.run(command + ['--resume'], check=True,
                           capture_output=True, text=True, timeout=30)
            self.assertEqual(json.loads((root / 'counter.json').read_text()), counts)


if __name__ == '__main__':
    unittest.main()
