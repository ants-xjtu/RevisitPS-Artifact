#!/usr/bin/env python3
"""Parse complete buffer-comparison runs without merging buffer configurations."""
from __future__ import annotations

import argparse
from bisect import bisect_left
import csv
import json
import math
from pathlib import Path
import shlex
import sys

NS3 = Path(__file__).resolve().parents[2]
BUFFERS = ('0.32', '0.44', '1.92')
FAMILIES = ('hadoop', 'storage', 'ai')
AI_CASES = [('Alltoall', 8), ('RingAllreduce', 8)] + [
    ('AlltoallV', n) for n in (8, 16, 32, 64, 128)]


def expected_keys(family):
    cases = AI_CASES if family == 'ai' else [
        ('FbHdp2015' if family == 'hadoop' else 'AliStorage2019', 1)]
    return {(buffer, fabric, workload, group) for buffer in BUFFERS
            for fabric in ('lossless', 'lossy') for workload, group in cases}


def load_records(root, run_id, family):
    base = root / 'artifact/results/400g-buffer'
    directory = base / family / 'runs' / run_id
    if not directory.exists():
        directory = base / 'all/runs' / run_id
    state = json.loads((directory / 'status.json').read_text())
    with (directory / 'manifest.csv').open() as handle:
        rows = [row for row in csv.DictReader(handle)
                if row['recipe'].startswith('buffer400_' + family + '_')]
    seen = set()
    records = []
    for row in rows:
        status = state['tasks'].get(row['task_id'], {})
        if status.get('status') != 'completed' or str(status.get('config_id')) != row['config_id']:
            raise ValueError('Task is not successfully completed: ' + row['task_id'])
        args = shlex.split(row['command'])
        def option(name):
            return args[args.index(name) + 1]
        buffer = option('--buffer')
        fabric = 'lossless' if option('--pfc') == '1' else 'lossy'
        key = (buffer, fabric, row['workload'], int(row['group_size']))
        if key in seen:
            raise ValueError('Duplicate buffer/workload configuration: ' + str(key))
        seen.add(key)
        topo = 'leaf_spine_L8_S16_400G_OS1' if family == 'hadoop' else 'fat_k8_400G_OS1'
        if (row['topology'] != topo or option('--bw') != '400'
                or option('--lb') != 'adaptive' or option('--cc') != 'dcqcn'):
            raise ValueError('Unexpected experiment settings: ' + row['task_id'])
        raw = root / 'mix/output' / row['config_id']
        config = dict(line.split(maxsplit=1) for line in (raw / 'config.txt').read_text().splitlines()
                      if len(line.split()) >= 2)
        if float(config['BUFFER_SIZE']) != float(buffer) or config['TOPOLOGY_FILE'] != 'config/' + topo + '.txt':
            raise ValueError('Raw config disagrees with manifest: ' + row['task_id'])
        records.append(dict(family=family, buffer_mb_per_100gbps=float(buffer),
                            fabric=fabric, workload=row['workload'],
                            group_size=int(row['group_size']), topology=topo,
                            config_id=row['config_id'], task_id=row['task_id'],
                            command=row['command'], raw_dir=str(raw)))
    if seen != expected_keys(family):
        raise ValueError(f'{family}: incomplete or unexpected matrix; '
                         f'missing={expected_keys(family) - seen}, extra={seen - expected_keys(family)}')
    return records


def flow_size_boundaries(flow_file, num_buckets=19):
    """Choose shared byte boundaries from offered flows, independent of completion."""
    with flow_file.open() as handle:
        expected = int(next(handle))
        sizes = sorted(int(line.split()[3]) for line in handle if line.strip())
    if len(sizes) != expected or len(sizes) < num_buckets:
        raise ValueError('Incomplete offered-flow input: ' + str(flow_file))
    bounds = [sizes[max(0, (i + 1) * len(sizes) // num_buckets - 1)]
              for i in range(num_buckets)]
    if len(set(bounds)) != num_buckets:
        raise ValueError('Offered-flow quantiles do not give distinct byte boundaries')
    return bounds


def parse_fixed_size_fct(filename, bounds):
    """Use identical (previous bound, bound] bins across buffer configurations."""
    bins = [[] for _ in bounds]
    with filename.open() as handle:
        for line in handle:
            fields = line.split()
            if len(fields) < 8:
                raise ValueError('Malformed FCT record: ' + str(filename))
            size, start, elapsed, ideal = map(int, fields[4:8])
            if not (start > 0 and start + elapsed < 10**19):
                continue
            index = bisect_left(bounds, size)
            if index == len(bounds) or ideal <= 0:
                raise ValueError('FCT record does not match offered-flow bins')
            bins[index].append(max(1.0, elapsed / ideal))
    if any(not bucket for bucket in bins):
        raise ValueError('Missing DCN FCT bucket: ' + str(filename))
    for bucket in bins:
        bucket.sort()
    return dict(avg=[sum(b) / len(b) for b in bins],
                p99=[b[min(len(b) - 1, int(len(b) * 0.99))] for b in bins],
                count=[len(b) for b in bins])


def parse_records(records, root):
    sys.path.insert(0, str(root / 'parser'))
    from parse_jct_with_ideal import (get_ranked_jct_data,
                                    calculate_ideal_jct_from_message_sizes,
                                    calculate_ideal_jct_for_workload)
    offered_path = None
    bounds = None
    for record in records:
        raw = Path(record['raw_dir'])
        config_id = record['config_id']
        if record['family'] == 'ai':
            ranked = get_ranked_jct_data(str(raw / (config_id + '_out_jct.txt')), 0, 10**19)
            if not ranked or len(ranked['avg_jcts_us']) != 128 // record['group_size']:
                raise ValueError('Missing collective groups: ' + config_id)
            if record['workload'] == 'AlltoallV':
                ideal = calculate_ideal_jct_from_message_sizes(
                    str(raw / (config_id + '_alltoallv_msg_sizes.txt')), 400)
            else:
                divisor = 7 if record['workload'] == 'Alltoall' else 14
                ideal = calculate_ideal_jct_for_workload(
                    record['workload'], 'uniform', 157286400 // divisor,
                    record['topology'], record['group_size'])
            if ideal is None or ideal <= 0:
                raise ValueError('Missing ideal CCT: ' + config_id)
            values = [float(x) for x in ranked['avg_jcts_us']]
            record.update(group_cct_us=values, cct_us=sum(values) / len(values),
                          ideal_cct_us=float(ideal))
            record['normalized_cct'] = record['cct_us'] / record['ideal_cct_us']
        else:
            config = dict(line.split(maxsplit=1) for line in (raw / 'config.txt').read_text().splitlines()
                          if len(line.split()) >= 2)
            flow_path = root / config['FLOW_FILE']
            if offered_path is None:
                offered_path = flow_path
                bounds = flow_size_boundaries(flow_path)
            elif flow_path != offered_path:
                raise ValueError('DCN comparisons must use the same offered-flow input')
            stats = parse_fixed_size_fct(raw / (config_id + '_out_fct.txt'), bounds)
            record.update(flow_size_buckets_bytes=bounds,
                          flow_size_binning='shared_offered_flow_quantile_upper_bounds',
                          offered_flow_file=str(flow_path), completed_flows_per_bucket=stats['count'],
                          avg_fct_slowdown=stats['avg'], p99_fct_slowdown=stats['p99'])
        for key in ('normalized_cct', 'cct_us', 'ideal_cct_us'):
            if key in record and not math.isfinite(record[key]):
                raise ValueError('Non-finite metric: ' + config_id)
    return records


def write_outputs(output, family, records, run_id):
    output.mkdir(parents=True, exist_ok=True)
    payload = dict(schema_version=1, run_id=run_id, family=family,
                   bandwidth_gbps=400, buffer_unit='MB/100Gbps', records=records)
    (output / (family + '.json')).write_text(json.dumps(payload, indent=2, allow_nan=False) + '\n')
    common = ['family', 'fabric', 'buffer_mb_per_100gbps', 'topology', 'workload', 'group_size', 'config_id']
    metrics = ['cct_us', 'ideal_cct_us', 'normalized_cct'] if family == 'ai' else [
        'bucket', 'flow_size_bytes', 'avg_fct_slowdown', 'p99_fct_slowdown']
    with (output / (family + '.csv')).open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=common + metrics)
        writer.writeheader()
        for record in records:
            base = {key: record[key] for key in common}
            if family == 'ai':
                writer.writerow(dict(base, **{key: record[key] for key in metrics}))
            else:
                for index, size in enumerate(record['flow_size_buckets_bytes']):
                    writer.writerow(dict(base, bucket=index + 1, flow_size_bytes=size,
                                         avg_fct_slowdown=record['avg_fct_slowdown'][index],
                                         p99_fct_slowdown=record['p99_fct_slowdown'][index]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--family', choices=('all',) + FAMILIES, default='all')
    parser.add_argument('--ns3-root', type=Path, default=NS3)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    root = args.ns3_root.resolve()
    output = args.output_dir or root / 'artifact/results/400g-buffer/parsed' / args.run_id
    families = FAMILIES if args.family == 'all' else (args.family,)
    # Check completeness of every requested family before expensive parsing.
    sources = {family: load_records(root, args.run_id, family) for family in families}
    for family, records in sources.items():
        write_outputs(output, family, parse_records(records, root), args.run_id)
        print(f'{family}: {len(records)} configurations -> {output / (family + ".json")}')


if __name__ == '__main__':
    main()
