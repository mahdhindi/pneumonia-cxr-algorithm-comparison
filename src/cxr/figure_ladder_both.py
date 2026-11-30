"""Fig. 2 of the paper: ablation ladder for GPT-6 Astra (chat) and GPT-6.2 Astra (API, 3 runs), with rivals."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BLUE, ORANGE = "#257de0", "#f47230"          # validated categorical slots 1-2
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
rows = ["A  zero-shot", "C  16 example images", "B  practice scores", "D  images + practice", "F  + channel report"]
gpt6 = {0: [0.519], 1: [0.599], 2: [0.737], 3: [0.745], 4: [0.876, 0.865, 0.838]}
gpt62 = {0: [0.602, 0.651, 0.660], 1: [0.681, 0.750, 0.702], 2: [0.785, 0.797, 0.797],
         3: [0.819, 0.803, 0.820], 4: [0.831, 0.853, 0.858]}
search = {2: (0.713, 0.790), 3: (0.719, 0.790), 4: (0.704, 0.775)}   # matched best-of-N: median, 95th pct.
refs = [(0.734, "CNN, 782 practice images (0.734)", (0, (4, 3)), 0, "right"),
        (0.882, "CNN, 4,424 training images (0.882)", (0, (4, 3)), 1, "right"),
        (0.893, "edge filters + selection rule, no LLM (0.893)", (0, (1, 2)), 2, "right")]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7})
fig, ax = plt.subplots(figsize=(5.0, 3.0))
y = np.arange(len(rows))[::-1].astype(float)
for i, yy in enumerate(y):
    if i in search:
        lo, hi = search[i]
        ax.add_patch(plt.Rectangle((lo, yy - 0.32), hi - lo, 0.64, color="#d9d9d9", lw=0, zorder=1))
    for vals, off, col, mk in ((gpt6[i], 0.14, BLUE, "o"), (gpt62[i], -0.14, ORANGE, "s")):
        v = np.array(vals)
        ax.scatter(v, np.full(len(v), yy + off), s=10, color=col, marker=mk, alpha=0.45, lw=0, zorder=3)
        m = v.mean()
        if len(v) > 1:
            sd = v.std(ddof=1)
            ax.plot([m - sd, m + sd], [yy + off] * 2, color=col, lw=1.6, zorder=3, solid_capstyle="round")
        ax.scatter([m], [yy + off], s=30, color=col, marker=mk, edgecolor="white", lw=1.2, zorder=4)
top = len(rows) - 0.5
for x, lab, ls, lvl, ha in refs:
    ax.plot([x, x], [-0.6, top + 0.33 * lvl + 0.05], color=INK2, lw=0.9, ls=ls, zorder=2)
    ax.text(x + (0.003 if ha == "left" else -0.003), top + 0.33 * lvl, lab, fontsize=5.8, color=INK2, ha=ha, va="bottom")
ax.set_yticks(y); ax.set_yticklabels(rows, color=INK)
ax.set_xlim(0.48, 0.96); ax.set_ylim(-0.6, len(rows) + 0.6)
ax.set_xlabel("Test AUROC (official test folder, n = 618)", color=INK)
ax.grid(axis="x", color=GRID, lw=0.6, zorder=0); ax.set_axisbelow(True)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(INK2); ax.tick_params(colors=INK2, length=0)
h = [plt.Line2D([], [], marker="o", color=BLUE, ls="", ms=6, label="GPT-6 Astra (chat)"),
     plt.Line2D([], [], marker="s", color=ORANGE, ls="", ms=6, label="GPT-6.2 Astra (API, 3 runs)"),
     plt.Rectangle((0, 0), 1, 1, color="#d9d9d9", label="matched random search")]
ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.42, -0.2), ncol=3, fontsize=6.2, frameon=False, handletextpad=0.3, columnspacing=1.2)
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(f"paper_lncs/figures/ladder_both.{ext}", dpi=300)
print("ok")
