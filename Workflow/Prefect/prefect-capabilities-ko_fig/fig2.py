# Workflow/Prefect/prefect-capabilities-ko_fig/fig2.py
"""Draw Fig 2 (Prefect core object relationships) as SVG or PNG, whichever file is smaller."""
__author__ = 'yRocket'
__version__ = "0.0.3+20261213"  # Semantic Versioning: Major.Minor.Patch+YYYYMMDD

import pathlib
from typing import Final

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.colors import TABLEAU_COLORS
from matplotlib.patches import FancyBboxPatch

matplotlib.use("Agg")
plt.rcParams["svg.fonttype"] = "path"  # store glyphs as paths so the figure renders without the font

__all__ = ["draw"]

CANVAS: Final[tuple[int, int]] = (1104, 1158)  # width, height in pixels; y grows downward like the source image
DPI: Final[int] = 100
FONT_SIZES: Final[dict] = {"box": 16.0, "layer": 14.5, "edge": 13.0}  # points
GRAY: Final[str] = TABLEAU_COLORS["tab:gray"]
GREEN: Final[str] = TABLEAU_COLORS["tab:green"]
LAYER_FILL: Final[tuple] = (*matplotlib.colors.to_rgb(GRAY), 0.06)
BLOCK_TINT: Final[float] = 0.18  # share of the layer color mixed into white for a block background
OUT_STEM: Final[pathlib.Path] = pathlib.Path(__file__).with_name("fig2")

# name: (left, top, right, bottom)
LAYERS: Final[dict[str, tuple[int, int, int, int]]] = {
    "Definition Layer": (40, 38, 536, 362),
    "Trigger Layer": (598, 38, 1093, 362),
    "Infrastructure Layer": (40, 409, 1093, 666),
    "Execution Layer": (40, 713, 1093, 916),
    "Output Layer": (40, 967, 1093, 1152),
}
# layer name: color whose tint fills the blocks of that layer
LAYER_COLORS: Final[dict[str, str]] = {
    "Definition Layer": TABLEAU_COLORS["tab:blue"],
    "Trigger Layer": TABLEAU_COLORS["tab:orange"],
    "Infrastructure Layer": TABLEAU_COLORS["tab:purple"],
    "Execution Layer": TABLEAU_COLORS["tab:green"],
    "Output Layer": TABLEAU_COLORS["tab:olive"],
}
# name: (left, top, right, bottom, edge color, layer name)
BOXES: Final[dict[str, tuple[int, int, int, int, str, str]]] = {
    "Flow": (88, 112, 490, 198, GRAY, "Definition Layer"),
    "Task": (88, 248, 490, 334, GRAY, "Definition Layer"),
    "Schedule / Automation": (635, 112, 1056, 198, GRAY, "Trigger Layer"),
    "Deployment": (635, 248, 1056, 334, GRAY, "Trigger Layer"),
    "Worker": (88, 486, 490, 573, GRAY, "Infrastructure Layer"),
    "Work Pool / Queue": (635, 486, 1056, 573, GRAY, "Infrastructure Layer"),
    "Flow Run": (88, 788, 490, 880, GREEN, "Execution Layer"),
    "Task Run": (635, 788, 1056, 880, GREEN, "Execution Layer"),
    "Result": (88, 1041, 490, 1125, GREEN, "Output Layer"),
    "State": (635, 1041, 1056, 1125, GREEN, "Output Layer"),
}
JUNCTION: Final[tuple[int, int]] = (567, 930)  # Flow Run and Task Run outputs meet here before the Output Layer
SPLIT_Y: Final[int] = 995  # the joined line turns toward Result and State at this height
# (polyline points, arrowhead at the end, label, label position)
EDGES: Final[list[tuple[list[tuple[int, int]], bool, str, tuple[int, int]]]] = [
    ([(289, 198), (289, 248)], True, "calls", (307, 214)),
    ([(490, 155), (561, 155), (561, 291), (635, 291)], True, "", (0, 0)),
    ([(845, 198), (845, 248)], True, "", (0, 0)),
    ([(845, 334), (845, 486)], True, "", (0, 0)),
    ([(490, 530), (635, 530)], True, "polls", (505, 502)),
    ([(289, 573), (289, 788)], True, "submits", (307, 679)),
    ([(490, 833), (635, 833)], True, "calls", (538, 806)),
    ([(289, 880), (289, JUNCTION[1]), JUNCTION], False, "", (0, 0)),
    ([(845, 880), (845, JUNCTION[1]), JUNCTION], False, "", (0, 0)),
    ([JUNCTION, (JUNCTION[0], SPLIT_Y), (289, SPLIT_Y), (289, 1041)], True, "", (0, 0)),
    ([JUNCTION, (JUNCTION[0], SPLIT_Y), (845, SPLIT_Y), (845, 1041)], True, "", (0, 0)),
]


def _y(top_down: float) -> float:
    """Convert a top-down pixel y to matplotlib's bottom-up y."""
    return CANVAS[1] - top_down


def _tint(color: str) -> tuple[float, float, float]:
    """Mix a color with white so that BLOCK_TINT of it remains; the result is opaque."""
    return tuple(1 - BLOCK_TINT * (1 - c) for c in matplotlib.colors.to_rgb(color))


def draw() -> pathlib.Path:
    """Draw the figure, save the smaller of SVG and PNG, delete the other, and return the saved path."""
    fig = plt.figure(figsize=(CANVAS[0] / DPI, CANVAS[1] / DPI), dpi=DPI, facecolor="white")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, CANVAS[0])
    ax.set_ylim(0, CANVAS[1])
    ax.axis("off")
    for name, (left, top, right, bottom) in LAYERS.items():
        ax.add_patch(FancyBboxPatch((left, _y(bottom)), right - left, bottom - top,
                                    boxstyle="round,pad=0,rounding_size=16",
                                    facecolor=LAYER_FILL, edgecolor=GRAY, linewidth=1.2))
        ax.text(left + 26, _y(top + 33), name, fontsize=FONT_SIZES["layer"], color=GRAY, va="center")
    if set(LAYER_COLORS) != set(LAYERS):
        raise ValueError(f"LAYER_COLORS keys {sorted(LAYER_COLORS)} differ from LAYERS keys {sorted(LAYERS)}")
    for name, (left, top, right, bottom, color, layer) in BOXES.items():
        ax.add_patch(FancyBboxPatch((left, _y(bottom)), right - left, bottom - top,
                                    boxstyle="round,pad=0,rounding_size=12",
                                    facecolor=_tint(LAYER_COLORS[layer]), edgecolor=color, linewidth=2.0))
        ax.text((left + right) / 2, _y((top + bottom) / 2), name, fontsize=FONT_SIZES["box"], fontweight="bold",
                ha="center", va="center")
    for points, arrow, label, (lx, ly) in EDGES:
        *body, (x1, y1) = points
        xs, ys = zip(*points)
        ax.plot(xs, [_y(y) for y in ys], color=GRAY, linewidth=2.0, solid_capstyle="butt")
        if arrow:
            x0, y0 = body[-1]
            ax.annotate("", xy=(x1, _y(y1)), xytext=(x0, _y(y0)),
                        arrowprops={"arrowstyle": "-|>,head_length=0.9,head_width=0.45", "color": GRAY,
                                    "linewidth": 2.0, "shrinkA": 0, "shrinkB": 0})
        if label:
            ax.text(lx, _y(ly), label, fontsize=FONT_SIZES["edge"], va="center")
    paths = {suffix: OUT_STEM.with_suffix(suffix) for suffix in (".svg", ".png")}
    for path in paths.values():
        fig.savefig(path, facecolor="white", dpi=DPI * 3 if path.suffix == ".png" else DPI)
    plt.close(fig)
    keep, drop = sorted(paths.values(), key=lambda p: p.stat().st_size)
    drop.unlink()
    print(f"saved {keep.name} ({keep.stat().st_size} bytes); removed {drop.name}")
    return keep


if __name__ == '__main__':
    draw()
