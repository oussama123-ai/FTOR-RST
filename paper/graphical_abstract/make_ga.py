import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

fig, ax = plt.subplots(figsize=(14, 5.6))
ax.set_xlim(0, 14); ax.set_ylim(0, 5.6); ax.axis("off")

def box(x, y, w, h, txt, fc, tc="white", fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=fc, ec="none"))
    ax.text(x + w/2, y + h/2, txt, ha="center", va="center",
            color=tc, fontsize=fs,
            fontweight="bold" if bold else "normal", wrap=True)

for x0, w, t in [(0.2, 4.0, "Clinical problem"),
                 (4.6, 5.2, "FTOR-RST method"),
                 (10.2, 3.6, "Results (held-out infants)")]:
    ax.add_patch(FancyBboxPatch((x0, 0.45), w, 4.6,
                                boxstyle="round,pad=0.02,rounding_size=0.15",
                                fc="#eef4fb", ec="#c9d6e6"))
    ax.text(x0 + w/2, 4.75, t, ha="center", fontsize=11,
            fontweight="bold", color="#1a2a44")

ax.text(7, 5.35,
        "FTOR-RST: robust, interpretable multimodal infant pain assessment",
        ha="center", fontsize=12.5, fontweight="bold")

# --- clinical problem ---
box(0.4, 3.5, 3.6, 0.7,
    "Newborn pain is hard to score:\nobservational scales vary between raters",
    "#8b2e2e", fs=9)
box(0.4, 2.55, 3.6, 0.7,
    "Sensors fail: modalities are\nmissing or noisy",
    "#8b2e2e", fs=9)
box(0.4, 1.6, 3.6, 0.7,
    "Pain levels are ordered:\na 2-level error is worse than 1",
    "#8b2e2e", fs=9)
box(0.4, 0.65, 3.6, 0.7,
    "Clinicians need inspectable rules",
    "#8b2e2e", fs=9)

# --- method ---
box(4.8, 3.6, 4.8, 0.7,
    "Facial + eye tracking + physiological + audio",
    "#2b6cb0", fs=9)
box(4.8, 2.5, 4.8, 0.9,
    "Rough-set criterion: fuzzy dependency + temporal\n"
    "consistency + ordinal relevance + reliability\n"
    "- redundancy",
    "#0b7285", fs=8.8, bold=True)
box(4.8, 1.55, 2.3, 0.7,
    "Ordinal IF-THEN\nrules", "#2f855a", fs=9)
box(7.3, 1.55, 2.3, 0.7,
    "Reliability-aware\ntransformer", "#6b46c1", fs=9)
box(4.8, 0.65, 4.8, 0.65,
    "Pain level: 0 | 1-2 | 3-4 | 5-6 | 7-8 | 9-10",
    "#c05621", fs=9)

for y in (3.5, 2.4, 1.45):
    ax.annotate("", xy=(7.2, y - 0.15), xytext=(7.2, y + 0.05),
                arrowprops=dict(arrowstyle="-|>", color="#444"))

# --- results: numbers updated to match Table II, Table V and the abstract ---
items = [
    ("99.5%",     "frame accuracy, clean data"),
    ("97.9%",     "accuracy, 30% of frames missing"),
    ("-29.0%",    "ordinal MAE, 30% missing (vs. RST-AMFT)"),
    ("80.1% vs 51.8%", "rule stability, 30% missing"),
    ("97.6%",     "cross-hospital accuracy"),
]
for i, (big, small) in enumerate(items):
    y = 3.95 - i * 0.78
    box(10.4, y - 0.3, 1.5, 0.6, big, "#2d3748", fs=10.5, bold=True)
    ax.text(12.0, y, small, va="center", fontsize=8.2, color="#1a2a44")

ax.text(7, 0.12,
        "Evidence: one dataset, 133 infants, two hospitals; intervals and tests computed per infant. "
        "Not validated for clinical use.",
        ha="center", fontsize=8.5, style="italic", color="#333")

plt.savefig("graphical_abstract_final.pdf", bbox_inches="tight")
plt.savefig("ga_preview.png", dpi=70, bbox_inches="tight")
print("Wrote graphical_abstract_final.pdf and ga_preview.png")