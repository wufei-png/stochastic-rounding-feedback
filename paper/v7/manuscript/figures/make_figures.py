"""Reproduce all three figures from the v1.0.0 stochastic rounding experiments."""

import argparse
import csv
import io
import math
from pathlib import Path
import subprocess

import matplotlib as mpl

mpl.use("pdf")
import matplotlib.pyplot as plt
from matplotlib import transforms
from matplotlib.lines import Line2D
from matplotlib.ticker import NullLocator


TAG = "v1.0.0"
COMMIT = "8ba615219d46842abb7672ee1b0ace22985fcb04"
POWERS = (8, 10, 12, 14, 16)
MESHES = tuple(2**k for k in POWERS)
LINKS = (0, 0.125, 0.5, 1, 2, 4)
DIMENSIONS = {"one": 1, "three": 3, "family": 4}
WIDTH = 380 / 72.27  # APT text width in inches


def read_tables(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args], text=True)

    if git("rev-parse", TAG + "^{commit}").strip() != COMMIT:
        raise ValueError(f"Expected {TAG} at {COMMIT}")

    def rows(path):
        return csv.DictReader(io.StringIO(git("show", f"{COMMIT}:{path}.csv")))

    def key(row):
        return row["task"], int(row["N"]), float(row["c"])

    jobs = {key(r): r for r in rows("frozen/jobs")}
    forecasts = {key(r): r for r in rows("frozen/predictions")}
    curve = {float(r["c"]): r for r in rows("frozen/curve")}
    geometry = {(DIMENSIONS[r["task"]], int(r["N"])): r for r in rows("results/geometry")}
    family = {(float(r["c"]), int(r["N"])): r for r in rows("results/family")}

    def check_job(row, task, n, c):
        job = jobs[task, n, c]
        pred = forecasts[task, n, c]
        if not (
            job["id"] == pred["id"]
            and job["n"] == row["n"]
            and int(job["R"]) == (2 if task == "family" else 1)
            and int(row["n"]) == (16384 if n == MESHES[-1] else 32768)
        ):
            raise ValueError(f"Unexpected schedule for {task}, N={n}, c={c}")
        same(row["h"], 1 / n)
        same(pred["h"], row["h"])
        return pred

    expected = {(c, n) for c in LINKS for n in MESHES if c * n ** (-0.25) <= 0.25}
    if set(family) != expected or len(geometry) != 15:
        raise ValueError("Unexpected mesh coverage")

    # Both results tables are already in units of h^(3/4). The frozen per-job
    # predictions, in contrast, are unscaled. The family job supplies all
    # three arms. Only its fresh large steps enter the geometry plot.
    for task, d in DIMENSIONS.items():
        for n in MESHES:
            g = geometry[d, n]
            pred = check_job(g, task, n, 0 if d == 4 else -1)
            for name, field in [("sync", "rms"), ("normal", "normal"), ("risk", "xi")]:
                same(g["pred_" + name], float(pred[field]) * n**0.75)
                same(g["pred_" + name], geometry[d, MESHES[0]]["pred_" + name])
            for suffix in ("", "_lo", "_hi"):
                if d == 1:
                    # Both are identically zero here. Ignore floating-point
                    # cancellation in the subtraction of the two losses.
                    same(g["normal" + suffix], 0)
                    same(g["risk" + suffix], 0)
                if d == 4:
                    same(g["risk" + suffix], family[0, n]["adj_large" + suffix])

    ratios = {"large": [], "block": [], "gamma": []}
    for (c, n), row in family.items():
        pred = check_job(row, "family", n, c)
        same(row["epsilon"], c * n ** (-0.25))
        same(row["epsilon"], pred["epsilon"])
        same(row["adj_gamma"], float(row["adj_block"]) - float(row["adj_fine"]))
        a = curve[c]
        shifted = curve[c * 2**0.25]
        same(row["xi_target"], float(a["psi"]) / 2)
        same(row["gamma_target"], float(a["gamma"]))
        same(row["gamma_target"], (float(a["psi"]) - 2 ** (-0.75) * float(shifted["psi"])) / 2)
        for arm in ratios:
            gamma = arm == "gamma"
            name = "gamma" if gamma else "xi"
            target = float(row[name + "_target"])
            same(target, float(pred[name]) * n**0.75)
            # The gamma columns already include the factor 1/2 and use
            # paired integration errors for the difference of the two terms.
            prefix = "gamma_" if gamma else ""
            extra = 1.96 * float(a[prefix + "se"]) + abs(float(a[prefix + "resolution"]))
            lower = float(row["adj_" + arm + "_lo"]) - extra * (1 if gamma else 0.5)
            ratios[arm].append(lower / target)

    print(f"{len(geometry)} geometry and {len(family)} weak-link records, five shared.")
    for arm, values in ratios.items():
        print(f"{arm}: minimum widened lower endpoint / prediction = {min(values):.5f}")
    for key in ("adj_large", "adj_gamma"):
        intervals = [interval(r, key) for r in family.values()]
        largest = max((hi - lo) / (2 * v) for v, lo, hi in intervals)
        print(f"{key}: largest relative simulation half-width = {largest:.4%}")
    return geometry, family, validation_rows(rows)


def same(x, y):
    if not math.isclose(float(x), float(y), rel_tol=1e-11, abs_tol=1e-13):
        raise ValueError(f"Inconsistent data: {x} and {y}")


INK = "#222A32"
BLUE = "#1C526E"
RUST = "#AD5729"
DARK = "#505962"
RULE = "#A6AFB5"
GRID = "#D8DDE0"
PALE = "#EBF1F4"
LABELS = ["0", "1/8", "1/2", "1", "2", "4"]


def set_style():
    mpl.rcdefaults()
    mpl.rcParams.update(
        {
            "pdf.fonttype": 42,
            "font.family": "STIXGeneral",
            "mathtext.fontset": "stix",
            "font.size": 8.4,
            "axes.titlesize": 9,
            "axes.linewidth": 0.5,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.edgecolor": DARK,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "xtick.color": INK,
            "ytick.color": INK,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "xtick.major.pad": 3.5,
            "ytick.major.pad": 3.5,
            "axes.axisbelow": True,
            "lines.solid_capstyle": "round",
            "lines.dash_capstyle": "butt",
        }
    )


def save(fig, path):
    fig.savefig(path, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def interval(row, field, divisor=1):
    centre, lo, hi = (float(row[field + suffix]) / divisor for suffix in ("", "_lo", "_hi"))
    if not lo <= centre <= hi:
        raise ValueError(f"Reversed interval for {field}")
    return centre, lo, hi


def series(ax, x, triples, colour, marker, *, size=3.4, open_mark=False, connect=True, cap=1.18):
    y, lo, hi = zip(*triples)
    if connect:
        ax.plot(x, y, color=colour, lw=0.72, zorder=2)
    err = [[v - lower for v, lower in zip(y, lo)], [upper - v for upper, v in zip(hi, y)]]
    ax.errorbar(
        x,
        y,
        yerr=err,
        fmt=marker,
        ecolor=colour,
        color=colour,
        mfc="white" if open_mark else colour,
        ms=size,
        mew=0.72,
        capsize=cap,
        elinewidth=0.65,
        zorder=3,
    )


def ratio_axis(ax):
    levels = [1, 2, 5, 10, 20, 50, 100]
    ref = 1
    ax.set_yscale("log")
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_ylim(0.91, 125)
    ax.set_yticks(levels, [str(t) for t in levels])
    for level in levels:
        ax.axhline(
            level,
            color=(INK if level == ref else GRID),
            lw=0.75 if level == ref else 0.42,
            zorder=0,
        )


def multiples(data, c, field, target):
    x = [k for k in POWERS if (c, 2**k) in data]
    rows = [data[c, 2**k] for k in x]
    return x, [interval(r, field, float(r[target])) for r in rows]


METRICS = [
    ("adj_large", "xi_target", BLUE, "o", r"(a)  Large-step loss gap  $\xi_L$"),
    ("adj_gamma", "gamma_target", RUST, "s", r"(b)  Error in the cost of reuse  $\Gamma$"),
]


D_STYLES = {
    1: (DARK, "^", True),
    3: (BLUE, "o", False),
    4: (RUST, "s", True),
}


def geometry_sketch(fig, y0):
    # Equal lengths on the two axes make the perpendicular segment and
    # the slope of the absolute-value function geometrically meaningful.
    def sketch(left, width):
        ax = fig.add_axes([left, y0, width, 0.265])
        ax.set_aspect("equal")
        ax.set_axis_off()
        return ax

    def axis(ax, start, end):
        ax.annotate(
            "",
            end,
            start,
            arrowprops=dict(
                arrowstyle="->", color=DARK, shrinkA=0, shrinkB=0, lw=0.55, mutation_scale=6
            ),
        )

    def formula(x, y, text, **kw):
        fig.text(x, y0 + y, text, va="center", ha="left", **kw)

    left = sketch(0.002, 0.216)
    left.set(xlim=(-0.6, 3.42), ylim=(-0.6, 3.32))
    axis(left, (-0.53, 0), (3.12, 0))
    axis(left, (0, -0.53), (0, 3.12))
    left.text(3.08, -0.09, r"$x_2$", ha="right", va="top")
    left.text(-0.07, 2.97, r"$x_3$", ha="right", va="top")
    left.plot([-0.4, 2.96], [-0.4, 2.96], color=BLUE, lw=1)
    left.text(1.66, 2.24, r"$x_2=x_3$", color=BLUE, rotation=45, ha="center", va="bottom")
    p, u, t = 1.57, 0.98, 0.126
    left.plot([p, p + u], [p, p - u], color=INK, lw=0.9)
    left.plot([p + t, p + 2 * t, p + t], [p + t, p, p - t], color=INK, lw=0.55)
    left.plot(p + u, p - u, "o", ms=3.45, color=INK)
    left.text(p + u + 0.16, p - u + 0.14, r"$x$", ha="left", va="bottom")
    formula(0.222, 0.205, r"(d)  Three dimensions", fontsize=9)
    formula(0.222, 0.134, r"$Y_{k,2}=Y_{k,3}$")
    formula(0.222, 0.077, "Normal distance")
    formula(0.222, 0.023, r"$|x_2-x_3|/\sqrt{2}$", color=BLUE, fontsize=9)

    right = sketch(0.483, 0.236)
    right.set(xlim=(-2.1, 2.1), ylim=(-0.5, 1.84))
    axis(right, (-2.04, 0), (2.04, 0))
    axis(right, (0, -0.21), (0, 1.68))
    right.text(2.04, 0.095, r"$x_4$", va="bottom", ha="right")
    right.plot([-1.94, 0, 1.94], [0.97, 0, 0.97], lw=1, color=RUST)
    right.text(-1.7, 1.05, r"$|x_4|/2$", color=RUST, ha="left", va="bottom")
    right.plot(0, 0, "o", ms=3.35, color=INK)
    right.text(-0.1, -0.125, r"$0$", ha="right", va="top")
    # Diagram units only. Starting at X_4=0, the event q_3-q_2=1 gives
    # X_4=eta/4. Both axes use the same scale, so the branch has slope 1/2.
    a = 1.23
    right.text(a, -0.125, r"$\eta/4$", ha="center", va="top", color=RUST)
    right.plot([a, a], [0, a / 2], color=INK, lw=0.6, ls=(0, (2, 1.5)))
    right.plot(a, a / 2, "s", ms=3.4, mfc="white", mec=RUST, mew=0.83)
    formula(0.742, 0.205, r"(e)  Four dimensions", fontsize=9)
    formula(0.742, 0.134, r"$Y_{k,4}=0$")
    formula(0.742, 0.077, r"If $X_{k,4}=0$,")
    formula(0.742, 0.023, r"$X_{k+1,4}=-\eta(q_2-q_3)/4$", color=RUST, fontsize=8.55)


def plot_geometry(data, out):
    height = 3.54
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, height))
    top = 1 - 0.25 / height
    bottom = top - 1.17 / height
    fig.subplots_adjust(left=0.055, right=0.985, bottom=bottom, top=top, wspace=0.335)
    panels = [
        ("sync", "(a)  Synchronous RMS", (0.30, 0.388), [0.31, 0.33, 0.35, 0.37]),
        ("normal", r"(b)  Lower bound on $W_2$", (0.131, 0.162), [0.135, 0.145, 0.155]),
        ("risk", "(c)  Signed loss gap", (-0.003, 0.054), [0, 0.02, 0.04]),
    ]
    for ax, (field, title, limits, ticks) in zip(axes, panels):
        ax.set_title(title, pad=5)
        ax.set_xlim(7.14, 16.89)
        ax.set_xticks(POWERS)
        ax.set_yticks(ticks)
        ax.set_ylim(*limits)
        ax.grid(axis="y", color=GRID, linewidth=0.47)
        ax.set_xlabel(r"$\log_2 N$", labelpad=1.8)
        for d, (colour, marker, empty) in D_STYLES.items():
            if d == 1 and field != "sync":
                continue
            rows = [data[d, n] for n in MESHES]
            # Separate near-coincident symbols, leaving each pair centred
            # at the tested abscissa.
            offset = {1: 0, 3: -0.323, 4: 0.323}[d] if field != "risk" else 0
            series(
                ax,
                [k + offset for k in POWERS],
                [interval(r, field) for r in rows],
                colour,
                marker,
                size=3.4 if d == 3 else 3.7,
                open_mark=empty,
                connect=field != "sync",
                cap=1.45,
            )

    # Put the coefficients in a separate strip in the same column order
    # as the three observations. Equal limits and exact zeros stay legible.
    y = bottom - 0.435 / height
    xcentres = [ax.get_position().x0 + ax.get_position().width / 2 for ax in axes]
    rule(fig, 0.013, 0.372, y + 0.047 / height)
    rule(fig, 0.628, 0.986, y + 0.047 / height)
    fig.text(
        0.50, y + 0.047 / height, "Limiting coefficients", va="center", ha="center", fontsize=8.4
    )
    for j, d in enumerate(D_STYLES):
        colour, marker, empty = D_STYLES[d]
        yc = y - (0.100 + j * 0.149) / height
        fig.add_artist(
            Line2D(
                [0.026],
                [yc],
                transform=fig.transFigure,
                marker=marker,
                ms=3.5,
                mew=0.75,
                color=colour,
                mfc="white" if empty else colour,
            )
        )
        fig.text(0.046, yc, rf"$d={d}$", va="center", ha="left")
        for x, (field, _, _, _) in zip(xcentres, panels):
            v = float(data[d, MESHES[0]]["pred_" + field])
            fig.text(x, yc, f"{v:.5f}" if v else "0", ha="center", va="center", color=colour)
    rule(fig, 0.013, 0.986, y - 0.535 / height)
    geometry_sketch(fig, 0.026)
    save(fig, out / "geometry.pdf")


def rule(fig, x0, x1, y):
    fig.add_artist(Line2D([x0, x1], [y, y], color=RULE, lw=0.45, transform=fig.transFigure))


def plot_links(data, out):
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.33), sharey=True)
    fig.subplots_adjust(left=0.086, right=0.874, top=0.817, bottom=0.171, wspace=0.52)
    for j, (ax, (key, target, colour, marker, title)) in enumerate(zip(axes, METRICS)):
        ratio_axis(ax)
        ax.set_xlim(7.7, 16.30)
        ax.set_xticks(POWERS)
        ax.set_xlabel(r"$\log_2 N$", labelpad=2)
        ax.set_title(title, x=0.515, pad=13)
        ax.text(1.087, 1.052, r"$c$", transform=ax.transAxes, ha="center", va="bottom")
        ax.text(1.255, 1.052, "Ratio", transform=ax.transAxes, ha="center", va="bottom")
        ax.plot(
            [1.025, 1.34], [1.023, 1.023], transform=ax.transAxes, clip_on=False, color=RULE, lw=0.5
        )
        for c, label in zip(LINKS, LABELS):
            x, rows = multiples(data, c, key, target)
            # A predetermined numerical forecast rescales the estimate and
            # both confidence limits, leaving integration sensitivity separate.
            series(ax, x, rows, colour, marker, size=3.05, open_mark=bool(j))
            y = rows[-1][0]
            ax.text(1.087, y, label, ha="center", va="center", transform=ax.get_yaxis_transform())
            ratio = f"{y:.2f}" if y < 10 else f"{y:.1f}"
            integer, fraction = ratio.split(".")
            for text, align in [(integer, "right"), ("." + fraction, "left")]:
                ax.text(
                    1.245,
                    y,
                    text,
                    ha=align,
                    va="center",
                    transform=ax.get_yaxis_transform(),
                    color=colour,
                )
    axes[0].set_ylabel("Estimate / leading prediction", labelpad=4)
    save(fig, out / "weak-link.pdf")


def validation_rows(rows):
    """Match the second-round scores to the frozen forecasts and paired outcomes."""
    root = "validation/v2/"
    pred = {int(r["id"]): r for r in rows(root + "frozen/predictions")}
    obs = {(int(r["id"]), r["target"]): r for r in rows(root + "results/outcomes")}
    scores = {(int(r["id"]), r["target"], r["model"]): r for r in rows(root + "results/score")}
    records = []
    if set(pred) != set(range(27)):
        raise ValueError("Expected 27 second-round configurations")
    for i, p in sorted(pred.items()):
        if p["task"] != ("abalone", "auto", "energy")[i // 9]:
            raise ValueError(f"Unexpected objective in row {i}")
        for target, method in [
            ("rms", "lead"),
            ("rms", "y"),
            ("Gamma", "local"),
            ("Gamma", "hybrid"),
        ]:
            measurement = obs[i, target]
            score = scores[i, target, method]
            for k in ("task", "N", "R", "g"):
                if not p[k] == measurement[k] == score[k]:
                    raise ValueError(f"Configuration {i}: inconsistent {k}")
            same(score["pred"], p[target + "_" + method])
            for k in ("value", "lo", "hi"):
                same(measurement[k], score[k])
        val, lo, hi = outcome(obs[i, "rms"])
        if lo <= 0:
            raise ValueError("RMS interval must be positive")
        # Transform both endpoints, reversing their order in the denominator.
        rms = []
        for method in ("lead", "y"):
            f = float(p["rms_" + method])
            rms.append(tuple(100 * (f / z - 1) for z in (val, hi, lo)))
        gamma = tuple(1e6 * z for z in outcome(obs[i, "Gamma"]))
        loss = [1e6 * float(p["Gamma_" + m]) for m in ("local", "hybrid")]
        records.append((p, rms, gamma, loss))
    return records


def outcome(row):
    v, lo, hi = (float(row[k]) for k in ("value", "lo", "hi"))
    if not lo <= v <= hi:
        raise ValueError("Invalid measurement interval")
    return v, lo, hi


def horizontal_bar(ax, y, triple, marker, colour, empty=False):
    v, lo, hi = triple
    ax.errorbar(
        v,
        y,
        xerr=[[v - lo], [hi - v]],
        fmt=marker,
        ms=2.42,
        color=colour,
        mew=0.65,
        mfc="white" if empty else colour,
        elinewidth=0.68,
        capsize=0.97,
        zorder=3,
    )


def legend_key(marker, colour, empty=False):
    return Line2D(
        [],
        [],
        marker=marker,
        ms=3.6,
        color=colour,
        ls="none",
        mfc="white" if empty else colour,
        mew=0.8,
    )


def plot_validation(data, out):
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(WIDTH, 5.43), gridspec_kw={"width_ratios": [1, 1.36]}
    )
    fig.subplots_adjust(left=0.172, right=0.992, top=0.912, bottom=0.048, wspace=0.116)
    yn = [i + 1.68 * (i // 9) for i in range(len(data))]
    for ax, title in [
        (left, "(a)  RMS forecast error (%)"),
        (right, r"(b)  Error in the cost of reuse  $10^6\Gamma$"),
    ]:
        ax.set_ylim(yn[-1] + 0.55, -2.08)
        ax.set_yticks([])
        ax.set_title(title, pad=17)
        ax.tick_params(axis="x", pad=3)
        limit = 5 if ax is left else 100
        for k in range(0, len(data), 9):
            top, bottom = yn[k] - 0.54, yn[k + 8] + 0.54
            ax.fill_betweenx([top, bottom], -limit, limit, fc=PALE, lw=0, zorder=-2)
            ax.vlines(0, top, bottom, color=RULE, lw=0.56, zorder=0)
            ax.axhline(top, color=RULE, lw=0.48, zorder=0)
        for k in range(27):
            if (k + 1) % 9:
                ax.axhline(yn[k] + 0.5, lw=0.38, color=GRID, zorder=0)
    left.set_xlim(-11.45, 5.72)
    left.set_xticks([-10, -5, 0, 5])
    right.set_xlim(-2080, 1630)
    right.set_xticks([-1800, -1200, -600, 0, 600, 1200])
    for ax, keys, labels in [
        (left, [legend_key("o", INK), legend_key("s", BLUE, True)], ["Leading", r"Discrete $Y$"]),
        (
            right,
            [legend_key("o", INK), legend_key("s", BLUE, True), legend_key("x", RUST)],
            ["Estimate", "Local", "Hybrid"],
        ),
    ]:
        ax.legend(
            keys,
            labels,
            loc="lower center",
            ncol=len(keys),
            bbox_to_anchor=(0.5, 1.005),
            frameon=False,
            columnspacing=1.1,
            handletextpad=0.35,
            borderpad=0,
            handlelength=0.8,
            borderaxespad=0,
            fontsize=8.4,
        )

    mix = transforms.blended_transform_factory(fig.transFigure, left.transData)
    cols = (0.042, 0.096, 0.143)
    for xpos, name in zip(cols, [r"$g$", r"$N$", r"$R$"]):
        left.text(xpos, -2.78, name, va="center", ha="center", transform=mix)
    groups = {"abalone": "Abalone", "auto": "Auto MPG", "energy": "Energy Efficiency"}
    for i, (item, rms, gamma, loss) in enumerate(data):
        y = yn[i]
        if i % 9 == 0:
            left.text(
                0.008,
                y - 1.125,
                groups[item["task"]],
                va="center",
                transform=mix,
                fontsize=8.5,
                fontweight="bold",
            )
            left.plot(
                [0.01, 0.172],
                [y - 0.54, y - 0.54],
                color=RULE,
                lw=0.48,
                transform=mix,
                clip_on=False,
            )
        for xpos, label in zip(cols, [f"{float(item['g']):.2f}", item["N"], item["R"]]):
            left.text(xpos, y, label, va="center", ha="center", transform=mix, fontsize=8.2)
        horizontal_bar(left, y - 0.18, rms[0], "o", INK)
        horizontal_bar(left, y + 0.18, rms[1], "s", BLUE, True)
        horizontal_bar(right, y - 0.314, gamma, "o", INK)
        right.plot(loss[0], y, "s", ms=2.35, mew=0.67, mfc="white", color=BLUE)
        right.plot(loss[1], y + 0.314, "x", ms=2.55, mew=0.75, color=RUST)
    save(fig, out / "validation.pdf")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="experiment Git repository")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    geometry, family, validation = read_tables(args.repo)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    set_style()
    plot_geometry(geometry, args.output_dir)
    plot_links(family, args.output_dir)
    plot_validation(validation, args.output_dir)


if __name__ == "__main__":
    main()
