"""Presentation-only styling for the paper's existing Matplotlib figures.

The batch runner calls this after the original script has computed its curves,
bars, scales and limits. No experiment parsing or aggregation is done here.
"""
import hashlib
import re

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.container import BarContainer
from matplotlib.colors import to_rgb, to_hex
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.ticker import FuncFormatter, NullLocator
from fct_axis_style import style_fct_xaxis
from centered_legend import centered_hatch_handlers


COLORS = ['#777777', '#d47b00', '#a00000', '#00a000', '#5060d0',
          '#9050a0', '#222222', '#009caa']
BASE = {'ECMP': '#777777', 'ConWeave': '#d47b00', 'RPS': '#a00000',
        'AR': '#00a000', 'DRILL': '#5060d0', 'BigSwitch': '#5060d0',
        'AR(Trim)': '#222222', 'AR(Trim + 1/2)': '#9050a0',
        'AR(+Slow Start)': '#d47b00', 'AR(Trim + Slow Start)': '#a00000',
        'AR (1/8)': '#5060d0', 'AR (1/32)': '#9050a0', 'AR (1/128)': '#009caa'}


def numeric_state(fig):
    """Hash all plotted coordinates, including clipped bars and CDF tails."""
    digest = hashlib.sha256()
    axes = []
    for ax in fig.axes:
        for line in ax.lines:
            for data in (line.get_xdata(), line.get_ydata()):
                digest.update(np.asarray(data, dtype=float).tobytes())
        bars = []
        for container in ax.containers:
            if isinstance(container, BarContainer):
                for bar in container:
                    xywh = [bar.get_x(), bar.get_y(), bar.get_width(), bar.get_height()]
                    digest.update(np.asarray(xywh, dtype=float).tobytes())
                    bars.append(xywh)
        axes.append({'xlim': list(ax.get_xlim()), 'ylim': list(ax.get_ylim()),
                     'xscale': ax.get_xscale(), 'yscale': ax.get_yscale(),
                     'lines': len(ax.lines), 'bars': len(bars)})
    return {'sha256': digest.hexdigest(), 'axes': axes}


def legend_label(label):
    # Baseline recovery modes are already defined in the paper's scheme table.
    label = re.sub(r'\((?:NAK\+GBN|NAK\+SR|RTO\+GBN)\)', '', label)
    return label.replace('DRILLGroup', 'DRILL').replace('CONWEAVE', 'ConWeave')


def series_colors(labels):
    result, used = [], set()
    for index, label in enumerate(labels):
        candidate = BASE.get(label, COLORS[index % len(COLORS)])
        if candidate in used:
            candidate = next((c for c in COLORS if c not in used), candidate)
        used.add(candidate)
        result.append(candidate)
    return result


def compact_number(value, _):
    if abs(value) >= 1000:
        return f'{value / 1000:g}K'
    return f'{value:g}'


def style_figure(fig, number, panel_name=''):
    if len(fig.axes) != 1:
        raise ValueError('Expected one plotting axis per paper panel')
    ax = fig.axes[0]
    source_state = numeric_state(fig)
    axis_mapping = None
    if number == 13:
        ax.set_ylim(0, 5)
        ax.set_yticks(np.arange(0, 6))
    if number == 11:
        # Explicitly requested axis adjustment: expand the occupied range,
        # retain every value, and moderately compress the high tail.
        average = panel_name.endswith('_avg.pdf') or panel_name.endswith('_avg')
        lower = 3 if average else 15
        if min(np.nanmin(line.get_ydata()) for line in ax.lines) < lower:
            raise ValueError('Figure 11 lower bound would clip curve data')
        # Expand only the crowded middle band; preserve the previous
        # normalized axis mapping below it and both outer endpoints.
        knots = np.array([3, 4.95, 6.3, 40] if average else [15, 23.2, 30, 250])
        base = np.log if average else lambda y: np.power(y, 0.25)
        undo = np.exp if average else lambda y: np.power(y, 4)
        base_knots = base(knots)
        target_knots = base_knots.copy()
        target_knots[2] += (0.15 if average else 0.10) * (base_knots[-1] - base_knots[0])
        forward = lambda y: np.interp(base(y), base_knots, target_knots)
        inverse = lambda y: undo(np.interp(y, target_knots, base_knots))
        probe = np.geomspace(knots[0], knots[-1], 200)
        if not (np.all(np.diff(forward(probe)) > 0)
                and np.allclose(inverse(forward(probe)), probe)
                and np.allclose(forward(np.linspace(knots[0], knots[1], 50)),
                                base(np.linspace(knots[0], knots[1], 50)))):
            raise AssertionError('Invalid piecewise axis mapping')
        ax.set_yscale('function', functions=(forward, inverse))
        axis_mapping = {'value_knots': knots.tolist(),
                        'normalized_positions': ((target_knots - base_knots[0]) /
                                                 (base_knots[-1] - base_knots[0])).tolist(),
                        'lower_band_unchanged': True}
        ax.set_ylim(bottom=lower)
        ax.set_yticks([3, 4, 5, 6, 10, 40] if average
                     else [15, 20, 25, 30, 50, 100, 250])
        ax.yaxis.set_major_formatter(FuncFormatter(compact_number))
        ax.yaxis.set_minor_locator(NullLocator())
    plt.rcParams.update({'text.usetex': False, 'font.family': 'DejaVu Serif',
                         'mathtext.fontset': 'dejavuserif'})
    original = numeric_state(fig)
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    handles, labels = ax.get_legend_handles_labels()
    preserve_source_style = number in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13)
    if preserve_source_style and ax.get_legend():
        # Source legends may be explicitly sorted independently of draw order.
        source_order = [text.get_text() for text in ax.get_legend().get_texts()]
        items = sorted(zip(handles, labels), key=lambda item: source_order.index(item[1]))
        handles, labels = map(list, zip(*items))
    labels = [legend_label(label) for label in labels]
    if number == 11:
        labels = ['AR(RTO+GBN)' if label == 'AR' else label for label in labels]
    if preserve_source_style:
        # Retain each original hue (and grey), only deepen it slightly.
        source_colors = [h.get_color() if isinstance(h, Line2D)
                         else h[0].get_edgecolor() for h in handles]
        colors = [to_hex(np.asarray(to_rgb(color)) * 0.85) for color in source_colors]
    else:
        colors = series_colors(labels)
    if number == 9:
        colors = [{'DRILL': '#0072B2', 'AR': '#7B3294'}.get(label, color)
                  for label, color in zip(labels, colors)]
    wide = number == 10
    fig.set_layout_engine(None)
    flow_sizes = number in (2, 4, 11, 12)
    fig.set_size_inches((3.45, 1.20) if wide else (1.68, 1.20 if flow_sizes else 1.08))
    if number == 3:
        # Match Figure 2's canvas so adjacent LaTeX captions align, and extend
        # the bars' plotting area down toward the single-line category labels.
        fig.set_size_inches(1.68, 1.20)
    if number == 13:
        # Give the four-category panel more room than the three-category panel.
        fig.set_size_inches(1.8264038472 if 'low-incast' in panel_name else 1.5335961528, 1.20)
    if number == 7:
        # Match the 62:38 panel split at the same physical scale.
        fig.set_size_inches(2.2056494778 if 'low-incast' in panel_name else 1.3643505222, 1.08)
    fig.subplots_adjust(left=0.14 if wide else 0.19 if number == 7 and 'low-incast' in panel_name else 0.23 if preserve_source_style else 0.26,
                        right=0.97 if wide or preserve_source_style else 0.93,
                        bottom=0.34 if flow_sizes else 0.20 if number in (3, 7) else 0.32 if number in (5, 8, 9) else 0.25,
                        top=0.95 if number in (5, 6, 8, 9) else 0.97)
    if number == 7:
        low = 'low-incast' in panel_name
        original_width = 2.10 if low else 1.47
        width = fig.get_figwidth()
        fig.subplots_adjust(left=(0.19 if low else 0.23) * original_width / width,
                            right=1 - 0.03 * original_width / width)
    if number == 13:
        # Keep margins, font sizes, and axes height equal in physical units.
        width = fig.get_figwidth()
        fig.subplots_adjust(left=0.3864 / width, right=1 - 0.0504 / width)
    if number in (8, 9):
        # Use a fuller CDF panel: reserve only the space required by labels,
        # and increase axes height without stretching the exported artwork.
        fig.set_size_inches(1.68, 1.32)
        fig.subplots_adjust(left=0.16, right=0.98, bottom=0.22, top=0.98)
    plt.rcParams['hatch.linewidth'] = 0.5 if number == 7 else 0.35
    for text in fig.findobj(Text):
        text.set_usetex(False)
        text.set_fontfamily('DejaVu Serif')
        text.set_fontweight('normal')
        text.set_color('black')
        text.set_fontsize(5.2)
    for index, (handle, color, label) in enumerate(zip(handles, colors, labels)):
        if isinstance(handle, Line2D):
            handle.set_color(color)
            handle.set_linewidth(1.15 if number in (5, 8, 9) else 0.95 if number in (10, 11, 12) else 0.7)
            handle.set_markersize(2.5)
            handle.set_markeredgewidth(0.5)
            handle.set_markeredgecolor(color)
            if preserve_source_style:
                if str(handle.get_markerfacecolor()).lower() != 'none':
                    handle.set_markerfacecolor(color)
            else:
                handle.set_markerfacecolor('none')
            if number == 10:
                handle.set_markerfacecolor('white')
            if number in (8, 9):
                # Sparse CDF markers distinguish nearby curves without altering data.
                handle.set_linestyle(('-', '--', ':', '-.',
                                      (0, (4, 1, 1, 1)),
                                      (0, (5, 2)))[index % 6])
                handle.set_marker(('o', 's', '^', 'D', 'v', '>')[index % 6])
                handle.set_markerfacecolor('white')
                handle.set_markersize(2.8)
                handle.set_markeredgewidth(0.65)
                cdf = np.asarray(handle.get_ydata(), dtype=float)
                # Stagger Figure 9's symbols so overlapping curves stay visible.
                levels = (np.linspace(0.12, 0.82, 6) + index * 0.025
                          if number == 9 else np.linspace(0.15, 0.9, 6))
                if number == 9:
                    handle.set_markersize(2.3)
                    handle.set_markeredgewidth(0.55)
                    levels = np.linspace(0.2, 0.85, 4) + index * 0.015
                    overlap_styles = {
                        'DRILL': ('-', 3.3, 3, 0.16),
                        'RPS': ((0, (5, 2)), 2.6, 5, 0.22),
                        'AR': ((0, (4, 1.5, 1, 1.5)), 3.3, 4, 0.28),
                    }
                    if label in overlap_styles:
                        linestyle, size, zorder, start = overlap_styles[label]
                        handle.set_linestyle(linestyle)
                        handle.set_markersize(size)
                        handle.set_zorder(zorder)
                        levels = start + np.arange(4) * 0.2
                positions = np.searchsorted(cdf, levels)
                positions = np.unique(positions[positions < len(cdf)])
                handle.set_markevery(positions.tolist())
                if number == 9 and label in ('DRILL', 'RPS', 'AR'):
                    # Draw white-backed symbols above every overlapping curve.
                    # Otherwise AR's purple stroke cuts through DRILL's blue
                    # triangle, making its upward outline look purple too.
                    ax.scatter(np.asarray(handle.get_xdata())[positions],
                               cdf[positions], marker=handle.get_marker(),
                               s=handle.get_markersize() ** 2,
                               facecolors='white', edgecolors=color,
                               linewidths=handle.get_markeredgewidth(),
                               zorder=20, label='_nolegend_')
                    handle.set_markevery([])
            # Preserve the source CDF / time-series sampling and line styles.
            if label == 'DRILL' and number != 9:
                handle.set_zorder(5)
            if number == 4 and 'leaf_spine' in panel_name:
                # Draw the narrow '+' last where AR, RPS and DRILL overlap.
                # Source curves use zorder=100, so assign every curve explicitly.
                handle.set_zorder({'AR': 3, 'RPS': 4, 'DRILL': 5}.get(label, 2))
            if number == 12:
                # Keep the narrow orange '+' in (a) and green 'x' in (b)
                # above the overlapping filled blue triangles.
                handle.set_zorder(5 if label in ('DRILL', 'AR(+Slow Start)') else 2)
        elif isinstance(handle, BarContainer):
            for bar in handle:
                # A full pattern must fit inside the small legend key: sparse
                # horizontal hatches otherwise render as an empty rectangle.
                if number in (6, 7, 13) and bar.get_hatch():
                    bar.set_hatch(bar.get_hatch() * 3)
                if number == 7 and 'w/o CC' in label:
                    # Dense, distinct textures remain recognizable in small keys.
                    bar.set_hatch({'DRILL w/o CC': '\\' * 8,
                                   'RPS w/o CC': 'x' * 8,
                                   'AR w/o CC': '.' * 8}[label])
                bar.set_edgecolor(color)
                bar.set_linewidth(0.4)
                bar.set_facecolor('white' if bar.get_hatch() else color)
    for spine in ax.spines.values():
        spine.set_color('black')
        spine.set_linewidth(0.5)
    ax.tick_params(axis='both', which='major', labelsize=5.2, pad=1,
                   length=2, width=0.5, colors='black', direction='out')
    ax.tick_params(axis='both', which='minor', length=1, width=0.4)
    ax.set_axisbelow(True)
    ax.grid(False, which='both')
    ax.grid(axis='y', linestyle=':', color='0.7', linewidth=0.5)
    bars = any(isinstance(h, BarContainer) for h in handles)
    if not bars:
        ax.grid(axis='x', linestyle=':', color='0.8', linewidth=0.4)

    # Keep categorical labels and numeric tick values from the original script.
    if number in (2, 4, 11, 12):
        style_fct_xaxis(ax)
    elif bars:
        texts = [tick.get_text().replace('A2Av-', 'A2Av\n')
                 for tick in ax.get_xticklabels()]
        ax.set_xticks(ax.get_xticks(), texts)
        for tick in ax.get_xticklabels():
            tick.set_rotation(0)
            tick.set_ha('center')
            tick.set_fontsize(5.2)
    if number in (5, 8, 9):
        # Keep the final four-digit tick inside the widened canvas.
        ax.get_xticklabels()[-1].set_ha('right')

    # Reduce crowded ticks on the near-log scale without changing its limits.
    if ax.get_yscale() == 'function' and number != 11:
        ticks = [t for t in ax.get_yticks() if ylim[0] <= t <= ylim[1]]
        # Auto-generated linear ticks can leave the bottom half of a near-log
        # axis unlabelled. Supply familiar values there, keeping the limits.
        candidates = [m * 10.0 ** e for e in range(-1, 6)
                      for m in (1, 2, 5)]
        ticks.extend(t for t in candidates if ylim[0] <= t <= ylim[1])
        ticks = sorted(set(ticks))
        transform = ax.yaxis.get_transform()
        bounds = transform.transform(np.asarray(ylim))
        kept = [ticks[0]]
        for tick in ticks[1:-1]:
            y = transform.transform(np.asarray([tick]))[0]
            last = transform.transform(np.asarray([kept[-1]]))[0]
            top_tick = transform.transform(np.asarray([ticks[-1]]))[0]
            if (y - last) / (bounds[1] - bounds[0]) >= 0.18 and (
                    top_tick - y) / (bounds[1] - bounds[0]) >= 0.18:
                kept.append(tick)
        ax.set_yticks([*kept, ticks[-1]])
        ax.yaxis.set_major_formatter(FuncFormatter(compact_number))
        ax.yaxis.set_minor_locator(NullLocator())
    elif ax.get_yscale() == 'linear':
        ax.yaxis.set_major_formatter(FuncFormatter(compact_number))

    xlabel = ax.get_xlabel().replace('Flow Size (Bytes)', 'Flow size (bytes)')
    ylabel = ax.get_ylabel().replace('FCT Slowdown', 'FCT slowdown')
    ylabel = ylabel.replace('Queue Length', 'Queue length')
    ax.set_xlabel('')
    ax.set_ylabel(ylabel, fontsize=5.3 if ylabel.startswith('Average') else 5.8)
    if preserve_source_style:
        ax.yaxis.labelpad = 1.5
    else:
        ax.yaxis.set_label_coords(-0.11 if wide else -0.21, 0.43 if flow_sizes else 0.5)
    bounds = ax.get_position()
    xlabel_text = None
    if xlabel:
        xlabel_text = fig.text((bounds.x0 + bounds.x1) / 2, 0.09 if number == 5 else 0.02, xlabel,
                 ha='center', va='bottom', fontsize=6.5,
                 fontfamily='DejaVu Serif')
    old_legend = ax.get_legend()
    if old_legend:
        old_legend.remove()
    loc = 'lower right' if number in (5, 8, 9) else 'upper left'
    if number == 2:
        loc = 'center'
    elif number == 3:
        loc = 'upper right'
    elif number == 6:
        loc = 'upper right'
    elif number == 13:
        loc = 'upper right'
    elif number == 7 and 'low-incast' in panel_name:
        loc = 'upper right'
    ncol = 1 if number in (2, 3, 5, 8) else 2
    legend_handles, legend_labels = handles, labels
    if number == 12 and any('Slow Start' in label for label in labels):
        # Group the two recovery variants by slow-start status, keeping
        # long labels together in one column so the key clears the curves.
        order = sorted(range(len(labels)), key=lambda i: ('Slow Start' in labels[i], i))
        legend_handles = [handles[i] for i in order]
        legend_labels = [labels[i] for i in order]
    legend_options = {'borderaxespad': 0.3}
    if number == 13:
        legend_options['bbox_to_anchor'] = (1.0, 0.96)
    legend = ax.legend(legend_handles, legend_labels, loc=loc, ncol=ncol,
                       handler_map=centered_hatch_handlers(legend_handles, linewidth=0.35),
                       frameon=bars or preserve_source_style,
                       prop={'family': 'DejaVu Serif', 'size': 4.5},
                       handlelength=2.0 if number in (8, 9, 10) else 1.6 if number in (7, 13) else 1.0,
                       handletextpad=0.25, labelspacing=0.1,
                       columnspacing=0.5,
                       facecolor='white',
                       edgecolor='dimgray' if preserve_source_style else 'none',
                       framealpha=1,
                       borderpad=0.1, **legend_options)
    legend.set_zorder(100)
    if preserve_source_style:
        legend.get_frame().set_linewidth(0.5)
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    # Refresh font properties on any tick labels created by set_ticks above.
    for text in ax.get_xticklabels() + ax.get_yticklabels():
        text.set_fontfamily('DejaVu Serif')
        text.set_fontweight('normal')
    # Fit long titles inside the fixed PDF canvas instead of changing its size.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    if number in (2, 3, 4, 8, 9, 10, 11, 12) and xlabel_text is not None:
        tick_bottom = min(tick.get_window_extent(renderer).y0
                          for tick in ax.get_xticklabels()
                          if tick.get_visible() and tick.get_text())
        xlabel_text.set_y((tick_bottom - 1.5 * fig.dpi / 72) / fig.bbox.height)
        xlabel_text.set_va('top')
    for text in fig.texts:
        box = text.get_window_extent(renderer)
        center = fig.transFigure.transform(text.get_position())[0]
        available = 2 * min(center - 3, fig.bbox.width - center - 3)
        if box.width > available:
            text.set_fontsize(text.get_fontsize() * available / box.width)
    title = ax.yaxis.label
    box = title.get_window_extent(renderer)
    center = (box.y0 + box.y1) / 2
    available = 2 * min(center - 3, fig.bbox.height - center - 3)
    if box.height > available:
        title.set_fontsize(title.get_fontsize() * available / box.height)
    styled = numeric_state(fig)
    if styled['sha256'] != source_state['sha256']:
        raise AssertionError('Style changed plotted coordinates')
    if styled != original:
        raise AssertionError('Style changed plotted values, limits or scales')
    if number == 13:
        # Record clipped values for the audit without drawing truncation marks.
        clipped = []
        for container in ax.containers:
            if not isinstance(container, BarContainer):
                continue
            for bar in container:
                if bar.get_height() <= ylim[1]:
                    continue
                clipped.append(float(bar.get_height()))
        axis_mapping = {'type': 'clipped_bars', 'ylim': list(ylim),
                        'clipped_values': clipped}
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    overflow = []
    ticks = [tick.label1 for axis, limits in [(ax.xaxis, xlim), (ax.yaxis, ylim)]
             for tick in axis.get_major_ticks() if limits[0] <= tick.get_loc() <= limits[1]]
    for text in [*fig.texts, ax.xaxis.label, ax.yaxis.label, *ticks, *legend.get_texts()]:
        if not text.get_visible() or not text.get_text():
            continue
        box = text.get_window_extent(renderer)
        if box.x0 < -0.5 or box.y0 < -0.5 or box.x1 > fig.bbox.width + 0.5 or box.y1 > fig.bbox.height + 0.5:
            overflow.append(text.get_text())
    return {'source': source_state, 'before': original, 'after': styled, 'legend': labels,
            'axis_mapping': axis_mapping,
            'display_axes': [{'ylim': list(a.get_ylim())} for a in fig.axes],
            'overflowing_text': overflow}
