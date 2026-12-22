"""Draw the README figures from the trained model and its metrics.

Usage: pip install matplotlib && python scripts/make_figures.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from phishguard.content.model import ContentModel, display_term

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
SURFACE, TEXT, MUTED, GRID = "#121a20", "#e8eef2", "#96a7b3", "#25333d"
PHISH, LEGIT = "#eb6263", "#338ced"
EXAMPLE = "Verify your account now, the meeting notes are attached"

plt.rcParams.update(
    {
        "font.family": ["Inter", "DejaVu Sans"],
        "font.size": 11,
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "text.color": TEXT,
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": TEXT,
        "axes.edgecolor": GRID,
    }
)


def barh(ax, labels: list[str], values, colors, digits: int = 2, suffix: str = "") -> None:
    """Thin horizontal bars with the value at the tip."""
    rows = np.arange(len(labels))[::-1]
    ax.barh(rows, values, height=0.55, color=colors)
    ax.set_yticks(rows, labels)
    ax.tick_params(length=0)
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    ax.axvline(0, color=MUTED, linewidth=1)
    ax.xaxis.set_visible(False)
    reach = max(abs(v) for v in values)
    for row, value in zip(rows, values, strict=True):
        text = f"{value:.{digits}f}".replace(".", ",") + suffix
        ax.text(
            value + np.copysign(reach * 0.02, value), row, text, va="center",
            ha="left" if value >= 0 else "right", color=TEXT, fontsize=10,
        )  # fmt: skip


def save(fig, name: str) -> None:
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)


def contributions(model: ContentModel) -> None:
    parts = model.explain(EXAMPLE, limit=8)
    items = parts["phishing"] + parts["legitimate"][::-1]
    fig, ax = plt.subplots(figsize=(9, 5.6))
    values = [t["impact"] for t in items]
    barh(ax, [t["label"] for t in items], values, [PHISH if v > 0 else LEGIT for v in values])
    ax.margins(x=0.12)
    legend = "Mavi: meşru yönünde   Kırmızı: phishing yönünde"
    ax.set_title(f"“{EXAMPLE}”\n{legend}", loc="left", fontsize=12, pad=14)
    save(fig, "nb-contributions.png")


def vocabulary(model: ContentModel) -> None:
    weights = model.term_weights()
    names = model.vectorizer.get_feature_names_out()
    order = np.argsort(weights)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.6))
    for ax, picks, color, title in (
        (axes[0], order[::-1][:14], PHISH, "En güçlü phishing ifadeleri"),
        (axes[1], order[:14], LEGIT, "En güçlü meşru ifadeler"),
    ):
        barh(ax, [display_term(names[i]) for i in picks], np.abs(weights[picks]), color)
        ax.set_title(title, loc="left", fontsize=13, pad=12)
        ax.margins(x=0.14)
    fig.tight_layout(w_pad=4)
    save(fig, "nb-vocabulary.png")


def sources(metrics: dict) -> None:
    names = {
        "nazario": "Nazario 2005–2019", "nazario_recent": "Nazario 2020–2024",
        "message_corpus": "message-corpus 2020–2026", "nazario_2025": "Nazario 2025 (harici)",
        "phishplens_phishing": "PhishPLENS phishing (harici)",
        "phishplens_ham": "PhishPLENS meşru (harici)",
        "spamassassin_ham": "SpamAssassin", "enron_ham": "Enron", "trec07_ham": "TREC 2007 (harici)",
        "other_notices_en": "Güncel bildirimler, İngilizce (harici)",
        "other_notices_tr": "Güncel bildirimler, Türkçe (harici)",
        "olta_tr_phishing": "OLTA-TR phishing (sentetik)", "olta_tr_ham": "OLTA-TR meşru (sentetik)",
    }  # fmt: skip
    rates = {}
    for evaluation in metrics["evaluations"]:
        if evaluation["name"].endswith(": hibrit, Phishing kategorisi"):
            rates |= evaluation["by_source"]
    phishing = (
        "nazario", "nazario_recent", "message_corpus", "nazario_2025", "phishplens_phishing",
        "olta_tr_phishing",
    )  # fmt: skip
    fig, ax = plt.subplots(figsize=(9, 5.4))
    barh(
        ax, [names[k] for k in names], [100 * rates[k]["flagged"] for k in names],
        [PHISH if k in phishing else LEGIT for k in names], 1, " %",
    )  # fmt: skip
    ax.margins(x=0.1)
    ax.set_title(
        "Phishing olarak işaretlenen e-posta oranı\nKırmızı: phishing kaynakları   Mavi: meşru kaynaklar",
        loc="left", fontsize=12, pad=14,
    )  # fmt: skip
    save(fig, "flag-rate-by-source.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    content_model = ContentModel.load(ROOT / "models" / "content_model.joblib")
    contributions(content_model)
    vocabulary(content_model)
    sources(json.loads((ROOT / "models" / "metrics.json").read_text(encoding="utf-8")))
