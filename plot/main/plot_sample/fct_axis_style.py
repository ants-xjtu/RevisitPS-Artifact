"""Shared flow-size ticks matching paper Figure 2 (without changing data)."""
import re
import numpy as np
from matplotlib.ticker import NullLocator


def size_label(size):
    size = float(size)
    if size < 10000:
        return f'{size / 1000:.1f}K'
    if size < 1000000:
        return f'{size / 1000:.0f}K'
    return f'{size / 1000000:.1f}M'


def style_fct_xaxis(ax, positions=None, sizes=None, minor_positions=None):
    limits = ax.get_xlim()
    if positions is None:
        ticks = [(x, t.get_text()) for x, t in zip(ax.get_xticks(), ax.get_xticklabels()) if t.get_text()]
        positions = [x for x, _ in ticks]
        labels = []
        for _, label in ticks:
            m = re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)([KM]?)', label.strip())
            labels.append(size_label(float(m[1]) * {'':1, 'K':1000, 'M':1000000}[m[2]]) if m else label)
    else:
        labels = [size_label(v) for v in sizes]
        # Small Hadoop buckets are closer than 0.1K. Retain enough precision
        # to distinguish different labelled sizes while using Figure 2 units.
        for i, label in enumerate(labels.copy()):
            if sum(size_label(v) == label for v in sizes) > 1:
                value = float(sizes[i])
                if value < 1000:
                    labels[i] = f'{value / 1000:.2f}K'
    if minor_positions is None:
        # A short tick at each unlabelled original bucket, as in Figure 2.
        x = sorted({float(v) for line in ax.lines for v in line.get_xdata()
                    if np.isfinite(v) and limits[0] <= v <= limits[1]})
        minor_positions = [v for v in x if not any(np.isclose(v,p) for p in positions)]
    ax.set_xticks(positions, labels, rotation=45, ha='right',
                  rotation_mode='anchor', fontsize=4.5, fontweight='normal')
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticks(minor_positions, minor=True)
    ax.tick_params(axis='x', which='major', labelsize=4.5, pad=2,
                   direction='out', length=2, width=.5)
    ax.tick_params(axis='x', which='minor', direction='out', length=1, width=.4)
    ax.set_xlim(*limits)
