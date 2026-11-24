"""Figures of the note that are computed, not drawn by hand. Run from the top folder of the repository:

    experiments/reference/.venv/bin/python -B paper/figures/make_figures.py            English
    experiments/reference/.venv/bin/python -B paper/figures/make_figures.py --lang ca  Catalan (.ca.png, kept out of Git)

grid-condition.png    the sampled centroid equals the axis only when the samples pair up around it
exit-regions.png      where in the input square the early exit applies, for the tank controller and the
                      left-right EEG controller at core shares 0 and 0.5
inference-times.png   time per inference of sampling, the early exit and the direct formula for the three
                      controllers, read from the stored results of the timed runs (nothing is timed here)
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "reference"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.lines  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402

# BLUE and ORANGE pass the categorical checks of a colour-vision validator on a white page (lightness, chroma,
# separation under simulated colour blindness, contrast); every series also has its own marker shape.
INK, MUTED, BLUE, ORANGE, FILL, PALE, RULE = "#23323d", "#5d6b76", "#2568a3", "#a5571c", "#dde6ec", "#f1f3f5", "#cfd6dc"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 10.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300, "savefig.bbox": "tight",
})

TEXT = {
    "en": {
        "pairs": "Samples in mirrored pairs", "nopairs": "Samples without partners",
        "y": "Output $y$, in grid steps", "mu": "Membership",
        "axis": "axis $c$", "sampled": "sampled centroid", "mirror": "mirror position",
        "tank": "(a) Tank controller\nas distributed", "eeg0": "(b) Left–right EEG controller\ncore share 0", "eeg5": "(c) Left–right EEG controller\ncore share 0.5",
        "level": "level", "change": "change of level", "conf": "confidence", "rate": "rate of change",
        "share": "{:.1f}% of the square",
        "g_tank": "Tank controller", "g_eeg": "Left–right EEG controller",
        "g_joint_overlap": "Joint controller, output terms with overlap",
        "g_joint_plain": "Joint controller, output terms without overlap",
        "shipped": "as distributed", "core": "core share {}", "exit_rate": "Exit rate",
        "sampling": "Sampling", "exit": "Early exit", "direct": "Direct formula",
        "time": "Time per inference (µs), logarithmic scale",
        "pyfuzzylite": "(a) pyfuzzylite", "numpy": "(b) NumPy engine", "untimed": "not timed",
    },
    "ca": {
        "pairs": "Mostres en parelles simètriques", "nopairs": "Mostres sense parella",
        "y": "Sortida $y$, en passos de graella", "mu": "Pertinença",
        "axis": "eix $c$", "sampled": "centroide mostrejat", "mirror": "posició simètrica",
        "tank": "(a) Controlador del dipòsit\ntal com es distribueix", "eeg0": "(b) Controlador esquerra-dreta\nper EEG, fracció de nucli 0",
        "eeg5": "(c) Controlador esquerra-dreta\nper EEG, fracció de nucli 0,5",
        "level": "nivell", "change": "canvi de nivell", "conf": "confiança", "rate": "velocitat de canvi",
        "share": "{:.1f}% del quadrat",
        "g_tank": "Controlador del dipòsit", "g_eeg": "Controlador esquerra-dreta per EEG",
        "g_joint_overlap": "Controlador d'articulació, amb solapament",
        "g_joint_plain": "Controlador d'articulació, sense solapament",
        "shipped": "tal com es distribueix", "core": "fracció de nucli {}", "exit_rate": "Taxa de sortida",
        "sampling": "Mostreig", "exit": "Sortida anticipada", "direct": "Fórmula directa",
        "time": "Temps per inferència (µs), escala logarítmica",
        "pyfuzzylite": "(a) pyfuzzylite", "numpy": "(b) Motor NumPy", "untimed": "no mesurat",
    },
}


def tri(y, c, w):
    return np.maximum(0.0, 1.0 - np.abs(y - c) / w)


def grid_condition(t, out):
    """A symmetric triangle of half-width 1.2 clipped at 0.7, sampled at the midpoints of ten unit cells. On the left
    its axis lies on a cell boundary, so the samples pair up around it; on the right it is moved by
    0.3 of a step and they do not."""
    W, CLIP = 1.2, 0.7
    sep = "," if t is TEXT["ca"] else "."
    ys = np.arange(10) + 0.5
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=True)
    for ax, c, title in ((axes[0], 5.0, t["pairs"]), (axes[1], 5.3, t["nopairs"])):
        yy = np.linspace(2.5, 7.5, 801)
        ax.fill_between(yy, np.minimum(CLIP, tri(yy, c, W)), color=FILL, lw=0)
        ax.plot(yy, np.minimum(CLIP, tri(yy, c, W)), color=INK, lw=1.4)
        b = np.minimum(CLIP, tri(ys, c, W))
        on = b > 0
        ax.vlines(ys[on], 0, b[on], color=BLUE, lw=1.6)
        ax.plot(ys[on], b[on], "o", color=BLUE, ms=4.5, zorder=3)
        ax.plot(2 * c - ys[on], b[on], "o", mfc="none", mec=MUTED, ms=8, mew=1.0, zorder=2)
        yc = float((ys * b).sum() / b.sum())
        ax.vlines(c, 0, 0.78, color=INK, lw=0.9, linestyles=(0, (2, 2)), zorder=4)
        ax.vlines(yc, 0, 0.78, color=ORANGE, lw=1.6, zorder=5)
        # The three notes sit above the vertical lines, so that a long label never crosses them.
        ax.text(2.6, 1.07, f"{t['axis']} = {c:.3f}".replace(".", sep), fontsize=9.5, color=INK, va="center")
        ax.text(2.6, 0.97, f"{t['sampled']} = {yc:.3f}".replace(".", sep), fontsize=9.5, color=ORANGE, va="center")
        ax.plot([2.72], [0.87], "o", mfc="none", mec=MUTED, ms=8, mew=1.0)
        ax.text(2.9, 0.87, t["mirror"], fontsize=9.5, color=MUTED, va="center")
        ax.set_title(title, fontsize=10.5, color=INK, pad=4)
        ax.set_xlim(2.5, 7.5)
        ax.set_ylim(0, 1.14)
        ax.set_xticks(range(3, 8))
        ax.set_yticks([0, CLIP])
        ax.set_yticklabels(["0", f"{CLIP:g}".replace(".", sep)])
        ax.set_xlabel(t["y"])
    axes[0].set_ylabel(t["mu"])
    fig.tight_layout(w_pad=2.0)
    fig.savefig(out)
    plt.close(fig)


def tank_exit_mask(levels, changes):
    """Early exit of tank2 as shipped, computed by pyfuzzylite itself: a defuzzifier that only
    records whether every fired rule points to one certified axis."""
    import fuzzylite as fl

    from flcommon import EXAMPLES, REL_TOL, axis_of, shared_axis

    engine = fl.FllImporter().from_file(os.path.join(EXAMPLES, "matlab", "tank2.fll"))
    ov = engine.output_variables[0]
    axes = {term.name: axis_of(term, ov.minimum, ov.maximum) for term in ov.terms}
    tol = REL_TOL * (ov.maximum - ov.minimum)
    seen = []

    class Record(fl.Centroid):
        def defuzzify(self, term, minimum, maximum):
            seen.append(shared_axis(term.terms, axes, tol) is not None)
            return 0.0

    ov.defuzzifier = Record(ov.defuzzifier.resolution)
    level, change = engine.input_variables
    mask = np.zeros((len(changes), len(levels)), dtype=bool)
    for j, ch in enumerate(changes):
        for i, lv in enumerate(levels):
            level.value, change.value = float(lv), float(ch)
            seen.clear()
            engine.process()
            mask[j, i] = bool(seen and seen[0])
    return mask


def exit_regions(t, out, n=400):
    import lean_engine

    sep = "," if t is TEXT["ca"] else "."
    cells = (np.arange(n) + 0.5) / n
    lv, ch = -1 + 2 * cells, -0.1 + 0.2 * cells
    x = -1 + 2 * cells
    panels = [(t["tank"], tank_exit_mask(lv, ch), (-1, 1, -0.1, 0.1), t["level"], t["change"])]
    for core, key in ((0.0, "eeg0"), (0.5, "eeg5")):
        X1, X2 = np.meshgrid(x, x)
        m = lean_engine.eligible_mask(X1.ravel(), X2.ravel(), core, "interior").reshape(n, n)
        panels.append((t[key], m, (-1, 1, -1, 1), t["conf"], t["rate"]))
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9))
    cmap = matplotlib.colors.ListedColormap([PALE, BLUE])
    for ax, (title, mask, ext, xl, yl) in zip(axes, panels):
        ax.imshow(mask, origin="lower", extent=ext, aspect="auto", cmap=cmap, vmin=0, vmax=1, interpolation="nearest")
        for s in ("top", "right"):
            ax.spines[s].set_visible(True)
        ax.set_title(title, fontsize=9.5, color=INK, pad=4, linespacing=1.25)
        share = t["share"].format(100 * mask.mean()).replace(".", sep)
        ax.set_xlabel(f"{xl}\n{share}", fontsize=9.5, linespacing=1.6)
        ax.set_ylabel(yl, fontsize=9.5, labelpad=1)
        ax.set_xticks([ext[0], 0, ext[1]])
        ax.set_yticks([ext[2], 0, ext[3]])
        ax.set_xticklabels([f"{v:g}".replace(".", sep).replace("-", "−") for v in (ext[0], 0, ext[1])], fontsize=9)
        ax.set_yticklabels([f"{v:g}".replace(".", sep).replace("-", "−") for v in (ext[2], 0, ext[3])], fontsize=9)
    fig.tight_layout(w_pad=1.2)
    fig.savefig(out)
    plt.close(fig)
    return [float(p[1].mean()) for p in panels]


def stored_times():
    """Median time per inference (µs) of each method, read from the result files of the timed runs on the EC2
    instance. Tank controller: median over the repeats. Left-right EEG controller: median over the eight
    participants whose classifier confidence moves (participant 3 is left out, as in the note). Joint
    controller: median over the five moving joints. Returns groups of rows; a row is
    (core share or None, exit rate on the timed inputs, {engine: (sampling, early exit, direct formula)})."""
    med = statistics.median
    ec2 = "ec2-xeon-2cpu-8gb"                             # the machine both timed runs were made on
    e1 = json.load(open(os.path.join(ROOT, "experiments", "follow-ups", "results", ec2, "e1", "e1.json")))
    p2 = json.load(open(os.path.join(ROOT, "experiments", "ur5", "results", ec2, "phase2", "phase2.json")))
    us = e1["tank2"]["stats"]["us"]
    groups = [("g_tank", [(None, e1["tank2"]["exit_share_as_shipped"],
                           {"pyfuzzylite": tuple(us[v][2] for v in ("sampled", "exit", "direct"))})])]
    people = [s for s in e1["w3"] if s["subject"] != 3]
    rows = []
    for i, design in enumerate(e1["w3"][0]["designs"]):
        times = {name: tuple(med(s["designs"][i][key]["stats"]["us"][v][2] for s in people) for v in ("sampled", "exit", "direct"))
                 for name, key in (("pyfuzzylite", "pyfuzzylite"), ("numpy", "lean"))}
        rows.append((design["core_share"], med(s["designs"][i]["eligible_share_timed_ticks"] for s in people), times))
    groups.append(("g_eeg", rows))
    joints = p2["joints"]
    for layout, closed, key in (("passino", "overlap", "g_joint_overlap"), ("interior", "direct", "g_joint_plain")):
        rows = []
        for i, d in enumerate(joints[0]["designs"]):
            if d["layout"] != layout:
                continue
            times = {eng: tuple(med(j["designs"][i][eng]["stats"]["us"][v][2] for j in joints) for v in ("sampled", "exit", closed))
                     for eng in ("pyfuzzylite", "numpy")}
            rows.append((d["core_share"], med(j["designs"][i]["exit_share"] for j in joints), times))
        groups.append((key, rows))
    return groups


def inference_times(t, out):
    """One row per controller and core share, one panel per engine; in each row the time per inference of
    sampling (ring), the early exit (diamond) and the direct formula (triangle) on a logarithmic axis."""
    ca = t is TEXT["ca"]

    def num(v, digits=0):
        text = f"{v:,.{digits}f}"
        return text.translate(str.maketrans(",.", ".,")) if ca else text

    groups = stored_times()
    lines, y = [], 0.0                                   # (y, kind, payload), top to bottom
    for key, rows in groups:
        lines.append((y, "head", t[key]))
        y += 1.0
        for row in rows:
            lines.append((y, "row", row))
            y += 1.0
        y += 0.55
    bottom = y - 0.55
    height = 0.215 * bottom + 0.95
    fig = plt.figure(figsize=(7.2, height))
    gs = fig.add_gridspec(1, 2, width_ratios=(1.75, 1.0), left=0.385, right=0.985, top=0.89, bottom=0.105, wspace=0.09)
    axes = [fig.add_subplot(gs[0, 0])]
    axes.append(fig.add_subplot(gs[0, 1], sharey=axes[0]))
    styles = (("sampling", dict(marker="o", mfc="white", mec=INK, mew=1.3, ms=6.6)),
              ("exit", dict(marker="D", mfc=BLUE, mec="white", mew=0.7, ms=5.4)),
              ("direct", dict(marker="^", mfc=ORANGE, mec="white", mew=0.7, ms=7.0)))
    label_x, rate_x = 0.012, 0.368                       # figure fractions: row labels and the exit-rate column
    for ax, eng, lim, ticks in ((axes[0], "pyfuzzylite", (9, 12000), (10, 100, 1000, 10000)),
                                (axes[1], "numpy", (3.6, 26), (5, 10, 20))):
        ax.set_xscale("log")
        ax.set_xlim(*lim)
        ax.set_ylim(bottom - 0.45, -0.35)
        ax.set_xticks(ticks)
        ax.set_xticklabels([num(v) for v in ticks], fontsize=9)
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.tick_params(axis="x", which="minor", length=2, color=RULE)
        ax.tick_params(axis="x", which="major", length=3, color=MUTED)
        ax.tick_params(axis="y", left=False, labelleft=False)
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_color(MUTED)
        ax.grid(axis="x", which="major", color=RULE, lw=0.6)
        ax.set_axisbelow(True)
        ax.set_title(t[eng], fontsize=10, color=INK, pad=5, loc="left")
        for yy, kind, row in lines:
            if kind != "row":
                continue
            times = row[2].get(eng)
            if times is None:
                ax.text(0.5, yy, t["untimed"], transform=ax.get_yaxis_transform(), ha="center", va="center", fontsize=9, color=MUTED)
                continue
            ax.plot([min(times), max(times)], [yy, yy], color=RULE, lw=1.1, zorder=2, solid_capstyle="round")
            for (name, style), value in zip(styles, times):
                ax.plot([value], [yy], ls="none", zorder=3 if name == "sampling" else 4, **style)
    for yy, kind, row in lines:
        ypos = axes[0].transData.transform((1.0, yy))[1] / fig.bbox.height
        if kind == "head":
            fig.text(label_x, ypos, row, fontsize=9.5, color=INK, va="center", fontweight="bold")
        else:
            core = t["shipped"] if row[0] is None else t["core"].format(f"{row[0]:g}".replace(".", "," if ca else "."))
            fig.text(label_x + 0.016, ypos, core, fontsize=9.5, color=INK, va="center")
            fig.text(rate_x, ypos, (num(100 * row[1], 1) + "%"), fontsize=9.5, color=INK, va="center", ha="right")
    head_y = axes[0].get_position().y1 + 5 / 72 / height     # the baseline of the panel titles
    fig.text(rate_x, head_y, t["exit_rate"], fontsize=10, color=INK, va="baseline", ha="right")
    handles = [matplotlib.lines.Line2D([], [], ls="none", label=t[name], **style) for name, style in styles]
    fig.legend(handles=handles, ncol=3, frameon=False, loc="upper right", bbox_to_anchor=(0.992, 1.005), fontsize=9.5,
               handletextpad=0.2, columnspacing=1.4, borderaxespad=0.2, labelcolor=INK)
    fig.text(0.5 * (axes[0].get_position().x0 + axes[1].get_position().x1), 0.016, t["time"], fontsize=9.5, color=INK, ha="center", va="bottom")
    fig.savefig(out, bbox_inches=None)
    plt.close(fig)
    return groups


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", choices=("en", "ca"), default="en")
    args = ap.parse_args()
    t = TEXT[args.lang]
    suffix = ".ca.png" if args.lang == "ca" else ".png"
    grid_condition(t, os.path.join(HERE, "grid-condition" + suffix))
    shares = exit_regions(t, os.path.join(HERE, "exit-regions" + suffix))
    print("shares of the input square with an early exit:", [round(100 * s, 2) for s in shares])
    for key, rows in inference_times(t, os.path.join(HERE, "inference-times" + suffix)):
        for core, rate, times in rows:
            print(f"{key:16s} core share {core!s:5s} exit rate {100 * rate:5.1f}%  " + "  ".join(
                f"{eng}: {a:8.1f} {b:8.1f} {c:6.2f}" for eng, (a, b, c) in times.items()))


if __name__ == "__main__":
    main()
