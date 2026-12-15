"""Draw the essay's charts and pictures into charts/.

Usage:  python src/make_charts.py
Run simulate.py and analyse.py first.

Plain, spreadsheet-style charts: white background, light grey gridlines, values
written on the bars, no notes on the chart. The two pictures (the line of
dominoes and the chalk score) are drawn here from scratch, so there are no
photos and nothing to license.

  01_the_line.png          a line of dominoes on the table
  02_six_love_chalk.png    six marks for us, none for them
  03_how_hands_end.png     how a million hands of pure luck end
  04_posing_pays.png       who goes out first, counted from the player who posed
  05_strategies.png        each strategy against pure luck, hand by hand
  06_small_edge.png        a small edge in a hand, a big edge in a match
  07_how_long.png          how many hands until someone gets six love
  08_beat_the_uncle.png    your chances against the Uncle
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
OUT = ROOT / "charts"
OUT.mkdir(exist_ok=True)

# Spreadsheet default colours.
BLUE, ORANGE, GREY, GOLD, DBLUE = "#4472C4", "#ED7D31", "#A5A5A5", "#FFC000", "#264478"
TEXT, GRID = "#404040", "#D9D9D9"

plt.rcParams.update({
    "font.family": "Carlito", "font.size": 12, "text.color": TEXT,
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT, "xtick.color": TEXT, "ytick.color": TEXT,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "figure.facecolor": "white", "axes.facecolor": "white",
})

F = json.loads((P / "findings.json").read_text())


def finish(fig, ax, title, name, source):
    if ax is not None and title:
        ax.set_title(title, fontsize=16, pad=14, color=TEXT)
    fig.tight_layout()
    if source:
        fig.text(0.01, -0.02, source, fontsize=9.5, color="#7F7F7F", ha="left", va="top")
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def pct(x, nd=0):
    return f"{x * 100:.{nd}f}%"


# ------------------------------------------------------------ pictures
PIP_SPOTS = {
    0: [], 1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)],
    4: [(-1, 1), (1, 1), (-1, -1), (1, -1)], 5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)],
    6: [(-1, 1), (-1, 0), (-1, -1), (1, 1), (1, 0), (1, -1)],
}


def draw_tile(ax, x, y, a, b, vertical=False, s=1.0):
    """One domino with its centre at x, y. Horizontal tiles are 2s by 1s."""
    w, h = (1 * s, 2 * s) if vertical else (2 * s, 1 * s)
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle=f"round,pad=0,rounding_size={0.12 * s}",
                                fc="#FFFDF7", ec="#3A3A3A", lw=1.6, zorder=3))
    if vertical:
        ax.plot([x - w / 2 + 0.12 * s, x + w / 2 - 0.12 * s], [y, y], color="#3A3A3A", lw=1.2, zorder=4)
        halves = [(x, y + s / 2, a), (x, y - s / 2, b)]
    else:
        ax.plot([x, x], [y - h / 2 + 0.12 * s, y + h / 2 - 0.12 * s], color="#3A3A3A", lw=1.2, zorder=4)
        halves = [(x - s / 2, y, a), (x + s / 2, y, b)]
    for cx, cy, n in halves:
        for dx, dy in PIP_SPOTS[n]:
            if n == 6 and not vertical:
                dx, dy = dy, dx
            ax.add_patch(Circle((cx + dx * 0.25 * s, cy + dy * 0.25 * s), 0.085 * s, color="#1C1C1A", zorder=5))


def the_line():
    """A hand in progress: the double six posed crosswise, tiles running both ways."""
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.set_xlim(-11.5, 11.5); ax.set_ylim(-4.2, 4.2); ax.axis("off"); ax.grid(False)
    ax.add_patch(Rectangle((-11.5, -4.2), 23, 8.4, color="#E9DCC4", zorder=0))
    draw_tile(ax, 0, 0, 6, 6, vertical=True)
    right = [(6, 3), (3, 3), (3, 5), (5, 1), (1, 4)]
    left = [(6, 2), (2, 2), (2, 0), (0, 5)]
    x = 0.5
    for a, b in right:
        if a == b:
            draw_tile(ax, x + 0.5, 0, a, b, vertical=True); x += 1
        else:
            draw_tile(ax, x + 1, 0, a, b); x += 2
    x = -0.5
    for a, b in left:
        if a == b:
            draw_tile(ax, x - 0.5, 0, a, b, vertical=True); x -= 1
        else:
            draw_tile(ax, x - 1, 0, b, a); x -= 2
    # a hand of tiles waiting at the bottom
    for i, (a, b) in enumerate([(4, 4), (5, 6), (0, 1)]):
        draw_tile(ax, -2.2 + i * 2.2, -3.0, a, b, vertical=False, s=0.75)
    ax.text(-11.0, 3.6, "Ends showing: 5 and 4", fontsize=13, color=TEXT, va="top")
    fig.savefig(OUT / "01_the_line.png", dpi=200, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def chalk():
    """Six love on the table in chalk."""
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.set_xlim(0, 100); ax.set_ylim(0, 50); ax.axis("off"); ax.grid(False)
    ax.add_patch(Rectangle((0, 0), 100, 50, color="#2F3B35", zorder=0))
    chalk_c = "#F2F2EE"
    ax.text(8, 33, "Us", fontsize=28, color=chalk_c, family="Carlito", va="center")
    ax.text(8, 13, "Them", fontsize=28, color=chalk_c, family="Carlito", va="center")
    ax.plot([30, 30], [4, 46], color=chalk_c, lw=2, alpha=0.7)
    rng = np.random.default_rng(6)
    xs = [38, 44, 50, 56]
    for x in xs:   # four strokes, then the slash, then the sixth
        j = rng.normal(0, 0.4, 2)
        ax.plot([x + j[0], x + j[1]], [25, 41], color=chalk_c, lw=4, solid_capstyle="round")
    ax.plot([34, 60], [27, 39], color=chalk_c, lw=4, solid_capstyle="round")
    ax.plot([68, 68.6], [25, 41], color=chalk_c, lw=4, solid_capstyle="round")
    ax.add_patch(Circle((48, 13), 5.5, fill=False, ec=chalk_c, lw=4))
    fig.savefig(OUT / "02_six_love_chalk.png", dpi=200, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


# ------------------------------------------------------------ charts
SIM = "Source: Filed Under Mhea domino simulation"


def how_hands_end():
    e = pd.read_csv(P / "million_hands_endings.csv")
    labels = ["Domino, posing team", "Domino, other team", "Blocked, posing team",
              "Blocked, other team", "Blocked and tied"]
    vals = e["share"].tolist()
    fig, ax = plt.subplots(figsize=(9, 4.6))
    colours = [BLUE, ORANGE, BLUE, ORANGE, GREY]
    y = np.arange(len(labels))[::-1]
    ax.barh(y, vals, color=colours, height=0.6)
    for yi, v in zip(y, vals):
        ax.text(v + 0.006, yi, pct(v, 1 if v < 0.02 else 0), va="center", fontsize=12)
    ax.set_yticks(y); ax.set_yticklabels(labels)
    ax.set_xlim(0, 0.52); ax.xaxis.set_major_formatter(lambda v, _: pct(v))
    ax.grid(axis="y", visible=False)
    finish(fig, ax, "How a million hands of dominoes end", "03_how_hands_end.png",
           f"{SIM}, 1,000,000 hands, all four players picking at random")


def posing_pays():
    s = pd.read_csv(P / "million_hands_who_goes_out.csv")
    labels = ["The poser", "Next player", "Poser's partner", "Last player"]
    vals = s["share_of_dominoes"].tolist()
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.bar(labels, vals, color=[BLUE, ORANGE, BLUE, ORANGE], width=0.6)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.008, pct(v), ha="center", fontsize=12)
    ax.set_ylim(0, 0.45); ax.yaxis.set_major_formatter(lambda v, _: pct(v))
    ax.grid(axis="x", visible=False)
    finish(fig, ax, "Who calls domino first", "04_posing_pays.png",
           f"{SIM}, hands that ended with a player going out, random play")


def strategies():
    d = pd.read_csv(P / "strategy_duel.csv")
    d = d[d["against"] == "Eeny Meeny"].set_index("strategy")
    order = ["Eeny Meeny", "Heavy Hand", "The Uncle"]
    vals = [d.loc[o, "win_share_of_decided"] for o in order]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.bar(order, vals, color=[GREY, ORANGE, BLUE], width=0.55)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.012, pct(v), ha="center", fontsize=13)
    ax.axhline(0.5, color="#7F7F7F", lw=1.2, ls="--")
    ax.set_ylim(0, 0.75); ax.yaxis.set_major_formatter(lambda v, _: pct(v))
    ax.grid(axis="x", visible=False)
    finish(fig, ax, "Hands won against a team playing pure luck", "05_strategies.png",
           f"{SIM}, 250,000 deals each played twice with the teams swapped")


def small_edge():
    groups = ["Heavy Hand", "The Uncle"]
    series = [
        ("One hand", [F["heavy_vs_random_hand_share"], F["uncle_vs_random_hand_share"]], GREY),
        ("A match, first to six", [F["first_to_six_heavy_match_win_share"], F["first_to_six_uncle_match_win_share"]], ORANGE),
        ("A match, six love rule", [F["reset_heavy_match_win_share"], F["reset_uncle_match_win_share"]], BLUE),
    ]
    x = np.arange(len(groups))
    w = 0.26
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for i, (lab, vals, c) in enumerate(series):
        bars = ax.bar(x + (i - 1) * (w + 0.02), vals, w, color=c, label=lab)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.015, pct(v), ha="center", fontsize=11.5)
    ax.axhline(0.5, color="#7F7F7F", lw=1.2, ls="--")
    ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=13)
    ax.set_ylim(0, 1.08); ax.yaxis.set_major_formatter(lambda v, _: pct(v))
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.08))
    finish(fig, ax, "Share won against pure luck", "06_small_edge.png",
           f"{SIM}, 100,000 matches for each rule")


def how_long():
    m = pd.read_csv(P / "matches.csv.gz")
    m = m[(m["rule"] == "reset") & (m["team_a"] == "random") & (m["team_b"] == "random")]
    bins = np.arange(0, 210, 10)
    counts, _ = np.histogram(m["hands"].clip(upper=200), bins=np.append(bins[:-1], 10_000))
    share = counts / len(m)
    labels = [f"{b + 1}-{b + 10}" for b in bins[:-2]] + ["191+"]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.bar(range(len(share)), share, color=BLUE, width=0.8)
    ax.set_xticks(range(len(share)))
    ax.set_xticklabels(labels, rotation=60, fontsize=10)
    ax.yaxis.set_major_formatter(lambda v, _: pct(v))
    ax.set_yticks([0, 0.05, 0.10, 0.15, 0.20])
    ax.set_xlabel("Hands played before someone gets six love")
    ax.grid(axis="x", visible=False)
    finish(fig, ax, "How long until six love", "07_how_long.png",
           f"{SIM}, 100,000 matches of pure luck under the six love rule")


def beat_uncle():
    labels = ["First to six", "Six love rule"]
    vals = [F["first_to_six_you_beat_uncle_share"], F["reset_you_beat_uncle_share"]]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    y = [1, 0]
    ax.barh(y, vals, color=[ORANGE, BLUE], height=0.45)
    for yi, v in zip(y, vals):
        ax.text(v + 0.006, yi, pct(v), va="center", fontsize=13)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=13)
    ax.set_xlim(0, 0.3); ax.xaxis.set_major_formatter(lambda v, _: pct(v))
    ax.grid(axis="y", visible=False)
    finish(fig, ax, "Your chance of beating the Uncle in a match", "08_beat_the_uncle.png",
           f"{SIM}, 100,000 matches for each rule, your team picking at random")


if __name__ == "__main__":
    the_line()
    chalk()
    how_hands_end()
    posing_pays()
    strategies()
    small_edge()
    how_long()
    beat_uncle()
    print("charts written to", OUT)
