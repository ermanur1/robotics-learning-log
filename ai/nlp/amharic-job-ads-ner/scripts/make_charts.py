
import glob
import json
import os

import matplotlib.pyplot as plt
import pandas as pd

OUT = "images"
os.makedirs(OUT, exist_ok=True)

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
SERIES = {"Rules (baseline)": "#257de0", "Model (AfroXLMR)": "#f47230", "Hybrid (rules + model)": "#00b894"}
KEYS = {"Rules (baseline)": "rules_v1", "Model (AfroXLMR)": "model_gold", "Hybrid (rules + model)": "hybrid"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "text.color": TEXT, "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.edgecolor": GRID, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "figure.dpi": 150,
})

overall = pd.read_csv("data/results_overall.csv", index_col=0)
groups = pd.read_csv("data/results_by_group.csv")


def title(ax, main, sub):
    ax.set_title(main, loc="left", fontsize=14, fontweight="bold", color=TEXT, pad=26)
    ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=10.5, color=TEXT2, va="bottom")


def grouped_bars(ax, categories, values_by_series, decimals=2, legend_y=-0.1, ncol=3):
    n = len(values_by_series)
    width = 0.8 / n
    for i, (name, values) in enumerate(values_by_series.items()):
        xs = [c + (i - (n - 1) / 2) * width for c in range(len(categories))]
        bars = ax.bar(xs, values, width * 0.92, color=SERIES[name], label=name, zorder=3)
        for b, v in zip(bars, values):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.{decimals}f}", ha="center",
                    va="bottom", fontsize=9, color=TEXT)
    ax.set_xticks(range(len(categories)), categories)
    ax.set_ylim(0, 1.08)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.tick_params(axis="both", length=0)
    ax.legend(frameon=False, ncol=ncol, loc="upper left", bbox_to_anchor=(0, legend_y))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(f"{OUT}/{name}.png", facecolor="white")
    plt.close(fig)


# 1. F1 per label: rules vs model vs hybrid
fig, ax = plt.subplots(figsize=(9, 5))
cols = ["F1 (all)", "F1 JOB_TITLE", "F1 COMPANY", "F1 LOCATION"]
grouped_bars(ax, ["All entities", "JOB_TITLE", "COMPANY", "LOCATION"],
             {n: [overall.loc[k, c] for c in cols] for n, k in KEYS.items()}, decimals=3)
title(ax, "F1 per label: rules, model and hybrid", "Entity-level F1 on the human-checked test ads")
save(fig, "f1_by_label")

# 2. Precision vs recall
fig, ax = plt.subplots(figsize=(7.5, 5.5))
names = {"rules_v1": "Rules v1", "rules_v2": "Rules v2", "model_gold": "Model (gold)",
         "model_gold_silver": "Model (gold + silver)", "hybrid": "Hybrid"}
color = {"rules_v1": "#257de0", "rules_v2": "#257de0", "model_gold": "#f47230",
         "model_gold_silver": "#f47230", "hybrid": "#00b894"}
for k, label in names.items():
    if k not in overall.index:
        continue
    r, p = overall.loc[k, "recall"], overall.loc[k, "precision"]
    ax.scatter(r, p, s=90, color=color[k], edgecolor="white", linewidth=2, zorder=3)
    ax.annotate(f"{label}  (F1 {overall.loc[k, 'F1 (all)']:.2f})", (r, p),
                xytext=(8, -14) if k == "model_gold_silver" else (8, 4),
                textcoords="offset points", fontsize=10, color=TEXT)
ax.set_xlabel("Recall: share of real entities found")
ax.set_ylabel("Precision: share of guesses that are right")
ax.grid(True, color=GRID, zorder=0)
ax.spines["left"].set_visible(True)
ax.tick_params(length=0)
title(ax, "Precision vs recall", "Each system on the test ads")
save(fig, "precision_recall")

# 3 and 4. Bias audit by region and by channel
for group, order, labels, name, ttl in [
        ("region", ["Addis Ababa", "outside Addis", "no place named"],
         ["Addis Ababa", "Outside Addis", "No place named"], "bias_region", "F1 by region named in the ad"),
        ("channel", ["Afriwork", "other channels"],
         ["Afriwork (fixed format)", "Other channels (free text)"], "bias_channel", "F1 by Telegram channel")]:
    g = groups[groups.group == group].set_index("value").reindex(order).dropna(how="all")
    fig, ax = plt.subplots(figsize=(9, 5))
    cats = [f"{l}\n({int(n)} ads)" for l, n in zip(labels, g["test ads"])]
    grouped_bars(ax, cats, {n: list(g[k]) for n, k in KEYS.items()}, legend_y=-0.17)
    title(ax, ttl, "Bias audit on the test ads")
    save(fig, name)

# 5. Validation F1 per epoch (from the step 7 training logs)
fig, ax = plt.subplots(figsize=(8, 4.8))
runs = {"gold": ("Gold only", "#f47230"), "gold_silver": ("Gold + silver", "#257de0")}
found, last_epoch = False, 1
for run, (label, c) in runs.items():
    states = (glob.glob(f"models/{run}/checkpoint-*/trainer_state.json")
              or glob.glob(f"/content/drive/MyDrive/nlp_assignment2/demo/{run}/trainer_state.json"))
    if not states:
        continue
    found = True
    logs = [json.load(open(s))["log_history"] for s in states]
    log = max(logs, key=len)                       # the checkpoint with the longest log
    pts = [(e["epoch"], e["eval_f1"]) for e in log if "eval_f1" in e]
    xs, ys = zip(*pts)
    last_epoch = max(last_epoch, int(max(xs)))
    best = max(range(len(ys)), key=ys.__getitem__)
    ax.plot(xs, ys, color=c, linewidth=2, marker="o", markersize=6, markeredgecolor="white", zorder=3,
            label=f"{label}: best {ys[best]:.2f} at epoch {int(xs[best])}")
if found:
    ax.set_xlim(0.5, last_epoch + 0.5)
    ax.set_xticks(range(1, last_epoch + 1))
    ax.set_ylim(0, 0.8)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Validation F1")
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.tick_params(length=0)
    ax.legend(frameon=False, loc="lower right")
    title(ax, "Validation F1 per epoch",
          "AfroXLMR; each run's saved log ends at its best epoch")
    save(fig, "training_curve")
else:
    plt.close(fig)
    print("no training logs found in models/ (Colab was reset after training): training_curve skipped")

print("saved:", sorted(os.listdir(OUT)))