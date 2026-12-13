#!/usr/bin/env python3
"""Render the main paper's asymmetric S3 panels in the compact 400G style."""
import argparse
import json
import shutil
from pathlib import Path

from plot_400g_buffer import plt, np, matplotlib, size_label
from fct_axis_style import style_fct_xaxis


ORDER = ('ECMP', 'ConWeave', 'RPS', 'AR', 'DRILL', 'SGLB')
COLORS = ('#777777', '#d47b00', '#a00000', '#00a000', '#5060d0', '#9050a0')
MARKERS = ('v', 'd', 'o', 's', '^', '>')


def draw(source, output, trimming, metric='p99', rto='320', ylim=(5, 400), yticks=None):
    series = json.loads(source.read_text())['data_series']
    expected = ({('RPS', False), ('AR', False), ('DRILL', False),
                 ('SGLB', False), ('RPS', True), ('AR', True)} if trimming else
                {(lb, False) for lb in ORDER})
    keyed = {}
    sizes = series[0]['flow_size_buckets_bytes']
    for record in series:
        lb = record['load_balancing_mode'].replace('DRILLGroup', 'DRILL')
        trim = 'IdealTrimming' in record['recovery_mechanism']
        key = (lb, trim)
        if key in keyed:
            raise ValueError(f'Duplicate series: {key}')
        values = record[f'{metric}_fct_slowdown']
        if (record['flow_size_buckets_bytes'] != sizes or len(values) != 19
                or not all(np.isfinite(v) and v > 0 for v in values)):
            raise ValueError(f'Invalid bins or metrics: {key}')
        if str(record['rto_high']) != rto or str(record['rto_low']) != rto:
            raise ValueError(f'Expected RTO H={rto}, L={rto} data')
        keyed[key] = values
    if set(keyed) != expected:
        raise ValueError(f'Unexpected series: {set(keyed)}')

    fig, ax = plt.subplots(figsize=(1.68, 1.20))
    for lb in ORDER:
        index = ORDER.index(lb)
        for trim in (False, True):
            if (lb, trim) not in keyed:
                continue
            color, marker = COLORS[index], MARKERS[index]
            if trim:
                color, marker = {'RPS': ('#d47b00', 'd'),
                                 'AR': ('#222222', 'v')}[lb]
            color = matplotlib.colors.to_hex(
                np.asarray(matplotlib.colors.to_rgb(color)) * 0.85)
            # Stagger symbols on coincident curves; draw their white backing
            # above every stroke so another series cannot recolor the outline.
            linestyle = (0, (2, 1.8)) if trim else '-'
            zorder = 2
            offset = 1 if trim else 0
            markersize = 2.8
            if lb == 'ConWeave':
                linestyle, zorder, offset, markersize = (0, (5, 2)), 2, 0, 3.2
            elif lb == 'DRILL':
                linestyle, zorder, offset, markersize = '-', 3, 1, 3.0
            elif lb == 'SGLB':
                linestyle, zorder, offset, markersize = (0, (2, 1.5)), 4, 2, 2.6
            positions = np.arange(offset, 19, 3)
            ax.plot(np.arange(19), keyed[lb, trim], color=color,
                    marker=marker, markersize=markersize, linewidth=0.95,
                    markevery=[], zorder=zorder,
                    markeredgewidth=0.65, markerfacecolor='white',
                    linestyle=linestyle,
                    label=f'{lb}(Trim)' if trim else lb)
            ax.scatter(positions, np.asarray(keyed[lb, trim])[positions],
                       marker=marker, s=markersize ** 2, facecolors='white',
                       edgecolors=color, linewidths=0.65, zorder=20 + zorder,
                       label='_nolegend_')
    ticks = list(range(0, 19, 2))
    ax.set_xticks(ticks)
    ax.set_xticks(range(1, 19, 2), minor=True)
    ax.set_xticklabels([size_label(sizes[i]) for i in ticks], rotation=45,
                       ha='right', rotation_mode='anchor', fontweight='normal')
    ax.tick_params(labelsize=5.2, pad=1, length=2, width=0.5)
    ax.tick_params(axis='x', which='major', labelsize=4.5, pad=2)
    ax.set_xlim(-0.8, 19)
    style_fct_xaxis(ax, ticks, [sizes[i] for i in ticks], list(range(1, 19, 2)))
    gamma = 0.001
    ax.set_yscale('function', functions=(lambda x: np.power(x, gamma),
                                        lambda y: np.power(y, 1 / gamma)))
    # Both panels use an upper limit of 400 on the near-log axis.
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks if yticks is not None else
                 ([5, 20, 100, 400] if trimming else [5, 10, 50, 400]))
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter('{x:g}'))
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_ylabel(f'{"P99" if metric == "p99" else "Average"} FCT slowdown', fontsize=5.8)
    ax.yaxis.labelpad = 1.5
    for spine in ax.spines.values():
        spine.set_linewidth(0.5)
    ax.grid(axis='y', linestyle=':', color='0.7', linewidth=0.5)
    ax.grid(axis='x', linestyle=':', color='0.8', linewidth=0.4)
    ax.set_axisbelow(True)
    legend = ax.legend(loc='upper left',
              ncol=2, fontsize=4.5, frameon=True,
              facecolor='white', edgecolor='dimgray', framealpha=1, borderpad=0.1,
              handlelength=1.8, handletextpad=0.25, labelspacing=0,
              columnspacing=0.5, borderaxespad=0.3)
    legend.get_frame().set_linewidth(0.5)
    legend.set_zorder(100)
    # Match the 400G panels; compact legends preserve space for the curves.
    fig.subplots_adjust(left=0.23, right=0.97, bottom=0.34, top=0.97)
    bounds = ax.get_position()
    fig.canvas.draw()
    tick_bottom = min(tick.get_window_extent(fig.canvas.get_renderer()).y0
                      for tick in ax.get_xticklabels() if tick.get_visible())
    fig.text((bounds.x0 + bounds.x1) / 2,
             (tick_bottom - 1.5 * fig.dpi / 72) / fig.bbox.height,
             'Flow size (bytes)', ha='center', va='top', fontsize=6.5)
    suffix = (f'_LBCombined_TrimVsRtoGbn_{metric}' if trimming else
              f'_rtoH{rto}_L{rto}_{metric}')
    name = source.stem + suffix
    for extension in ('pdf', 'png'):
        fig.savefig(output / f'{name}.{extension}', dpi=300)
    plt.close(fig)
    return output / f'{name}.pdf'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', required=True, type=Path,
                        help='Asymmetric trial JSON root with fig14 and fig16 subdirectories')
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--paper-dir', type=Path, help='Also replace both main-paper PDFs')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Serif', 'font.size': 6,
                         'pdf.fonttype': 42, 'ps.fonttype': 42})
    for folder, trimming in [('fig14_asym_dcn_fct', False),
                             ('fig16_asym_packet_trim_rto', True)]:
        sources = list((args.input_dir / folder).glob('*AsymBw10pct_R0.5*.json'))
        if len(sources) != 1:
            raise ValueError(f'Expected exactly one S3 JSON in {folder}')
        result = draw(sources[0], args.output_dir, trimming)
        print(result)
        if args.paper_dir:
            target = args.paper_dir / 'figures/evaluation/asymmetric/hadoop' / result.name
            if not target.is_file():
                raise FileNotFoundError(target)
            backup = args.output_dir / 'backup' / result.name
            backup.parent.mkdir(exist_ok=True)
            if not backup.exists():
                shutil.copy2(target, backup)
            shutil.copy2(result, target)


if __name__ == '__main__':
    main()
