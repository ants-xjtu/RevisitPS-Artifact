#!/usr/bin/env python3
"""Plot the 10 subpanels of the new 400G buffer-comparison section."""
import argparse
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from fct_axis_style import style_fct_xaxis, size_label as figure2_size_label
from centered_legend import centered_hatch_handlers

BUFFERS = (0.32, 0.44, 1.92)
COLORS = ('#a00000', '#00a000', '#5060d0')
AI_CASES = [('Alltoall', 8), ('RingAllreduce', 8)] + [
    ('AlltoallV', group) for group in (8, 16, 32, 64, 128)]
AI_LABELS = ['AllToAll', 'Ring-AllReduce', 'AllToAllv-8', 'AllToAllv-16',
             'AllToAllv-32', 'AllToAllv-64', 'AllToAllv-128']


def validate(payload):
    family = payload['family']
    if payload.get('bandwidth_gbps') != 400 or payload.get('buffer_unit') != 'MB/100Gbps':
        raise ValueError('Expected 400Gbps data with MB/100Gbps buffer units')
    cases = AI_CASES if family == 'ai' else [
        ('FbHdp2015' if family == 'hadoop' else 'AliStorage2019', 1)]
    expected = {(buf, fabric, workload, group) for buf in BUFFERS
                for fabric in ('lossless', 'lossy') for workload, group in cases}
    keyed = {}
    for record in payload['records']:
        key = (record['buffer_mb_per_100gbps'], record['fabric'],
               record['workload'], record['group_size'])
        if key in keyed:
            raise ValueError('Duplicate configuration: ' + str(key))
        keyed[key] = record
        values = [record['normalized_cct']] if family == 'ai' else (
            record['avg_fct_slowdown'] + record['p99_fct_slowdown'])
        if any(not math.isfinite(value) or value <= 0 for value in values):
            raise ValueError('Invalid/missing metrics: ' + str(key))
        if family != 'ai' and any(len(record[k]) != 19 for k in (
                'avg_fct_slowdown', 'p99_fct_slowdown', 'flow_size_buckets_bytes')):
            raise ValueError('DCN data must have all 19 flow-size quantile bins')
    if set(keyed) != expected:
        raise ValueError('Incomplete matrix: refusing to plot missing values as zeros')
    return keyed


def save(fig, ax, output, name):
    ax.grid(axis='y', linestyle=':', color='0.7')
    ax.set_axisbelow(True)
    ax.legend(title='AR (RTO+GBN)', loc='lower center',
              bbox_to_anchor=(0.5, 1.02), ncol=3, frameon=False)
    fig.tight_layout()
    for extension in ('pdf', 'png'):
        fig.savefig(output / (name + '.' + extension), bbox_inches='tight', dpi=180)
    plt.close(fig)
    print(output / (name + '.pdf'))


def plot_ai_compact(keyed, fabric, output):
    """Half-column panel, with typography sized for the final paper layout."""
    # The main paper shows representative cases; the full plot retains all seven.
    cases = [case for case in AI_CASES
             if case[0] != 'AlltoallV' or case[1] >= 32]
    with plt.rc_context({'font.size': 6, 'axes.labelsize': 7,
                         'axes.linewidth': 0.5, 'hatch.linewidth': 0.4}):
        fig, ax = plt.subplots(figsize=(1.65, 1.08))
        x = np.arange(len(cases)) * 0.75
        width = 0.17
        for index, (buffer, color, hatch) in enumerate(zip(
                BUFFERS, ('#a00000', '#a0a0a0', '#00a000'), ('', '', '////'))):
            values = [keyed[(buffer, fabric, workload, group)]['normalized_cct']
                      for workload, group in cases]
            ax.bar(x + (index - 1) * width, values, width,
                   edgecolor=color, facecolor=color if not hatch else 'white',
                   hatch=hatch, linewidth=0.4, label=f'{buffer:g}')
        ax.set_xticks(x)
        ax.set_xticklabels(['A2A', 'AllR', 'A2Av\n32', 'A2Av\n64', 'A2Av\n128'],
                           fontsize=5.7)
        ax.set_ylabel('Normalized CCT', labelpad=1, fontsize=6)
        # Same scale for both fabrics, with space above the bars for the legend.
        peak = max(record['normalized_cct'] for record in keyed.values())
        ax.set_ylim(0, max(3.3, peak * 1.35))
        ax.set_yticks(np.arange(0, math.floor(ax.get_ylim()[1]) + 1))
        ax.tick_params(axis='both', length=2, width=0.5, pad=1)
        ax.margins(x=0.025)
        ax.grid(axis='y', linestyle=':', color='0.75', linewidth=0.4)
        ax.set_axisbelow(True)
        ax.legend(loc='upper left', ncol=3, frameon=False, fontsize=5.5,
                  handler_map=centered_hatch_handlers(ax.get_legend_handles_labels()[0]),
                  title='Buffer (MB/100Gbps)', title_fontsize=5.5,
                  handlelength=0.9, handletextpad=0.3, columnspacing=0.7,
                  borderaxespad=0.3, labelspacing=0.2)
        fig.subplots_adjust(left=0.19, right=0.99, bottom=0.24, top=0.98)
        name = f'bufsz_fat_k8_{fabric}_AR_RTOGBN_norm_compact'
        for extension in ('pdf', 'png'):
            fig.savefig(output / (name + '.' + extension), dpi=300)
        plt.close(fig)
        print(output / (name + '.pdf'))


def plot_ai(keyed, fabric, output):
    fig, ax = plt.subplots(figsize=(11, 4.5))
    x = np.arange(len(AI_CASES))
    width = 0.24
    # Match the paper's existing AI buffer figures: red, gray, hatched green.
    for index, (buffer, color, hatch) in enumerate(zip(
            BUFFERS, ('#a00000', '#a0a0a0', '#00a000'), ('', '', '////'))):
        values = [keyed[(buffer, fabric, workload, group)]['normalized_cct']
                  for workload, group in AI_CASES]
        ax.bar(x + (index - 1) * width, values, width, edgecolor=color,
               facecolor=color if not hatch else 'white', hatch=hatch, linewidth=1.5,
               label=f'{buffer:g} MB/100Gbps')
    ax.set_xticks(x)
    ax.set_xticklabels(AI_LABELS, rotation=18, ha='right')
    ax.set_ylabel('Normalized CCT')
    ax.set_ylim(bottom=0)
    save(fig, ax, output, f'bufsz_fat_k8_{fabric}_AR_RTOGBN_norm')


def size_label(size):
    return figure2_size_label(size)


def set_dcn_y_axis(ax, values, log_y):
    # Match the earlier FCT figures' near-log power scale and numeric labels.
    if log_y:
        ax.set_yscale('log')
    else:
        gamma = 0.001
        ax.set_yscale('function', functions=(
            lambda x: np.power(x, gamma),
            lambda y: np.power(y, 1 / gamma)))
    # Leave space for the three-line legend above the data on this scale.
    lower, upper = min(values) / 1.15, max(values) * 2
    candidates = np.array([mantissa * 10.0 ** exponent
                           for exponent in range(
                               math.floor(math.log10(lower)) - 1,
                               math.ceil(math.log10(upper)) + 1)
                           for mantissa in (1, 1.5, 2, 2.5, 5)])
    bottom = candidates[candidates <= lower][-1]
    top = candidates[candidates >= upper][0]
    targets = np.geomspace(bottom, top, 5)
    ticks = sorted(set(float(candidates[np.argmin(
        np.abs(np.log(candidates / target)))]) for target in targets))
    # Avoid crowded labels next to the upper endpoint on the small panels.
    if len(ticks) > 2 and np.log(top / ticks[-2]) / np.log(top / bottom) < 0.18:
        ticks.pop(-2)
    ax.set_ylim(bottom, top)
    ax.set_yticks(ticks)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda value, _: f'{value / 1000:g}K' if abs(value) >= 1000 else f'{value:g}'))
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())


def plot_dcn(keyed, family, fabric, metric, output, log_y):
    workload = 'FbHdp2015' if family == 'hadoop' else 'AliStorage2019'
    fig, ax = plt.subplots(figsize=(1.68, 1.20))
    # Share the axis convention across both fabrics.
    sizes = [record['flow_size_buckets_bytes'] for record in keyed.values()]
    for buffer, color, marker in zip(BUFFERS, COLORS, ('o', 's', '^')):
        record = keyed[(buffer, fabric, workload, 1)]
        ax.plot(np.arange(19), record[metric + '_fct_slowdown'], color=color,
                marker=marker, markersize=2.5, linewidth=0.7,
                markeredgewidth=0.65, markerfacecolor='none', label=f'{buffer:g} MB/100Gbps')
    ticks = list(range(0, 19, 2))
    ax.set_xticks(ticks)
    ax.set_xticks(list(range(1, 19, 2)), minor=True)
    if all(size == sizes[0] for size in sizes):
        ax.set_xticklabels([size_label(sizes[0][i]) for i in ticks],
                           rotation=45, ha='right', rotation_mode='anchor',
                           fontweight='normal')
        ax.set_xlabel('Flow size (bytes)', fontsize=6.5, labelpad=2)
    else:
        # Different completion sets may move quantile boundaries. Do not
        # label all three curves with one buffer configuration's flow sizes.
        ax.set_xticklabels([f'{(i + 1) * 100 / 19:.0f}' for i in ticks])
        ax.set_xlabel('Flow-size quantile (%)', fontsize=6.5, labelpad=2)
    ax.tick_params(labelsize=6, pad=1, length=2, width=0.5)
    ax.tick_params(axis='x', which='major', labelsize=4.5, pad=2)
    ax.tick_params(axis='y', which='major', labelsize=5.2)
    ax.set_xlim(-0.8, 19)
    if all(size == sizes[0] for size in sizes):
        style_fct_xaxis(ax, ticks, [sizes[0][i] for i in ticks], list(range(1, 19, 2)))
    xlabel = ax.get_xlabel()
    ax.set_xlabel('')
    ax.set_ylabel(('Average' if metric == 'avg' else 'P99') + ' FCT slowdown',
                  fontsize=5.8 if metric == 'p99' else 5.3)
    ax.yaxis.set_label_coords(-0.21, 0.43)
    values = [v for record in keyed.values() for v in record[metric + '_fct_slowdown']]
    set_dcn_y_axis(ax, values, log_y)
    if family == 'storage' and fabric == 'lossless' and metric == 'p99':
        ax.set_ylim(10, 150)
        ax.set_yticks([10, 20, 50, 150])
    for spine in ax.spines.values():
        spine.set_linewidth(0.5)
    topo = 'leaf_spine_L8_S16' if family == 'hadoop' else 'fat_k8'
    ax.grid(axis='y', linestyle=':', color='0.7', linewidth=0.5)
    ax.grid(axis='x', linestyle=':', color='0.8', linewidth=0.4)
    ax.set_axisbelow(True)
    ax.legend(loc='upper left', fontsize=5.2, frameon=False,
              handlelength=1.2, handletextpad=0.35, labelspacing=0.2,
              borderaxespad=0.3)
    # Fixed geometry prevents tick labels from changing panel proportions.
    fig.subplots_adjust(left=0.26, right=0.93, bottom=0.34, top=0.97)
    bounds = ax.get_position()
    fig.text((bounds.x0 + bounds.x1) / 2, 0.02, xlabel,
             ha='center', va='bottom', fontsize=6.5)
    name = f'AR_RTOGBN_{topo}_400G_{fabric.title()}_bufsz_{metric}'
    for extension in ('pdf', 'png'):
        fig.savefig(output / (name + '.' + extension), dpi=300)
    plt.close(fig)
    print(output / (name + '.pdf'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--family', choices=('all', 'hadoop', 'storage', 'ai'), default='all')
    parser.add_argument('--dcn-log-y', action='store_true')
    parser.add_argument('--ai-compact', action='store_true',
                        help='Draw AI panels for two panels within one paper column')
    args = parser.parse_args()
    plt.rcParams.update({'font.family': 'DejaVu Serif', 'font.size': 12,
                         'axes.labelsize': 15, 'pdf.fonttype': 42, 'ps.fonttype': 42})
    families = ('hadoop', 'storage', 'ai') if args.family == 'all' else (args.family,)
    datasets = {}
    for family in families:
        payload = json.loads((args.input_dir / (family + '.json')).read_text())
        if payload['family'] != family:
            raise ValueError('Family does not match filename: ' + family)
        datasets[family] = validate(payload)
    for family, keyed in datasets.items():
        output = args.output_dir / family
        output.mkdir(parents=True, exist_ok=True)
        for fabric in ('lossless', 'lossy'):
            if family == 'ai':
                (plot_ai_compact if args.ai_compact else plot_ai)(keyed, fabric, output)
            else:
                for metric in ('avg', 'p99'):
                    plot_dcn(keyed, family, fabric, metric, output, args.dcn_log_y)


if __name__ == '__main__':
    main()
