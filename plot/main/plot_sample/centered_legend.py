"""Draw legend hatches relative to each key, independently of PDF page position.

Matplotlib's native hatch tiles are anchored to the canvas. In a small legend
key, a stripe can therefore sit against the border or disappear altogether.
Use the same hatch path and physical spacing, with a central stripe in each key.
The plotted bars and boxes retain their original hatches.
"""
import matplotlib as mpl
from matplotlib.container import BarContainer
from matplotlib.legend_handler import HandlerPatch, update_from_first_child
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path
from matplotlib.transforms import Affine2D


class CenteredHatchHandler(HandlerPatch):
    def __init__(self, hatch_linewidth=None, **kwargs):
        super().__init__(**kwargs)
        self.hatch_linewidth = hatch_linewidth

    def create_artists(self, legend, orig_handle, xdescent, ydescent,
                       width, height, fontsize, trans):
        frame, = super().create_artists(
            legend, orig_handle, xdescent, ydescent,
            width, height, fontsize, trans)
        hatch = frame.get_hatch()
        if not hatch:
            return [frame]

        # The hatch path is a one-inch tile. Preserve its physical density;
        # translate its center to the center of the legend key.
        cx, cy = width / 2 - xdescent, height / 2 - ydescent
        horizontal = hatch.count('-') + hatch.count('+')
        vertical = hatch.count('|') + hatch.count('+')
        dx = 6 / vertical if vertical else 0
        dy = 6 / horizontal if horizontal else 0
        transform = Affine2D().scale(72).translate(cx - 36 - dx, cy - 36 - dy)
        color = frame.get_edgecolor()
        linewidth = (mpl.rcParams['hatch.linewidth'] if self.hatch_linewidth is None
                     else self.hatch_linewidth)
        texture = PathPatch(Path.hatch(hatch), transform=transform + trans,
                            facecolor=color, edgecolor=color,
                            linewidth=linewidth, capstyle='butt')
        texture.set_clip_path(frame)
        frame.set_hatch(None)
        return [frame, texture]


def centered_hatch_handlers(handles, linewidth=None):
    """Return per-handle handlers; leave line and solid-fill keys untouched."""
    handlers = {}
    for handle in handles:
        source = handle.patches[0] if isinstance(handle, BarContainer) else handle
        if isinstance(source, Patch) and source.get_hatch():
            options = ({'update_func': update_from_first_child}
                       if isinstance(handle, BarContainer) else {})
            handlers[handle] = CenteredHatchHandler(linewidth, **options)
    return handlers
