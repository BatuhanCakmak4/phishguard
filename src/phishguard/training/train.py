"""End-to-end training: load, split, select, tune on validation, report on test."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from joblib import Parallel, delayed
from sklearn.metrics import average_precision_score

from .. import config
from ..content.analyzer import is_supported
from ..content.model import LAPLACE_ALPHA, ContentModel, display_term
from ..data.corpus import load_corpus
from ..data.split import assign_splits
from .evaluate import evaluate
from .tune import hybrid_scores, tune

MAX_GROUPS_PER_SOURCE = 4_000
GRID = {"min_df": [2, 5], "max_features": [20_000, 50_000, 100_000]}
LIMITATIONS = [
    "Model yalnızca İngilizce metinle eğitildi. Diğer dillerde içerik modülü skora katılmaz.",
    "Meşru e-postalar çoğunlukla 2000'li yıllardan, phishing örnekleri ise 2005–2026 arasından. "
    "Model kısmen dönem farkını da öğrenmiş olabilir; güncel meşru e-postalarda yanlış pozitif "
    "oranı bu tablodakinden yüksek çıkar. Elle yapılan denemede sıradan bir kargo bildirimi ve bir "
    "oturum açma bildirimi Phishing olarak işaretlendi.",
    "Meşru veri setlerinde SPF/DKIM/DMARC sonucu neredeyse yok. Başlık modülünün yanlış pozitif "
    "oranı bu yüzden gerçek posta kutusunda ayrıca ölçülmelidir.",
    "Risk skoru doğrulanmış bir olasılık değildir.",
]


def _fit(texts: list[str], labels: list[int], validation: list[str], truth: np.ndarray, params: dict) -> dict:
    model = ContentModel.train(texts, labels, **params)
    quality = average_precision_score(truth, model.log_odds(validation))
    return params | {"average_precision": round(float(quality), 5)}


def score_table(model: ContentModel, frame: pd.DataFrame) -> pd.DataFrame:
    texts = frame["text"].tolist()
    content = model.scores(texts)
    content[[not is_supported(model, t) for t in texts]] = np.nan
    return pd.DataFrame(
        {
            "content": content,
            "url": frame["url_score"].to_numpy(dtype=float),
            "header": frame["header_score"].to_numpy(dtype=float),
        }
    )


def train_from_frame(
    frame: pd.DataFrame,
    counts: dict,
    model_dir: Path,
    max_groups: int = MAX_GROUPS_PER_SOURCE,
    grid: dict | None = None,
) -> dict:
    data = assign_splits(frame, max_groups, config.RANDOM_SEED)
    parts = {name: part.reset_index(drop=True) for name, part in data.groupby("split")}
    train, validation, test = parts["train"], parts["validation"], parts["test"]
    texts, labels = train["text"].tolist(), train["label"].tolist()
    truth = validation["label"].to_numpy()

    grid = grid or GRID
    options = [dict(zip(grid, values, strict=True)) for values in product(*grid.values())]
    search = Parallel(n_jobs=min(3, len(options)))(
        delayed(_fit)(texts, labels, validation["text"].tolist(), truth, o) for o in options
    )
    best = max(search, key=lambda r: r["average_precision"])
    params = {k: best[k] for k in grid}
    model = ContentModel.train(texts, labels, **params)
    model.fit_scale(validation["text"].tolist(), truth)
    scoring, weight_grid = tune(score_table(model, validation), truth)

    # The test and external sets are touched only from here on.
    evaluations = []

    def report(part: pd.DataFrame, title: str) -> None:
        y, scores = part["label"].to_numpy(), score_table(model, part)
        hybrid = hybrid_scores(scores, scoring.weights)
        no_header = hybrid_scores(scores.assign(header=np.nan), scoring.weights)
        for values, threshold, name in (
            (hybrid, scoring.phishing_threshold, "hibrit, Phishing kategorisi"),
            (hybrid, scoring.suspicious_threshold, "hibrit, Suspicious ve üzeri"),
            (no_header, scoring.phishing_threshold, "başlıksız metin girişi, Phishing kategorisi"),
            (np.nan_to_num(scores["content"].to_numpy()), 50.0, "yalnızca Naive Bayes, 50 eşiği"),
        ):
            evaluations.append(evaluate(y, (values >= threshold).astype(int), f"{title}: {name}"))
            by_source = {}
            for source, index in part.groupby("source").groups.items():
                by_source[source] = {
                    "n": len(index),
                    "flagged": round(float(np.mean(values[index] >= threshold)), 4),
                }
            evaluations[-1]["by_source"] = by_source

    report(test, "Test")
    if "external" in parts:
        report(parts["external"], "Harici kaynak")

    weights = model.term_weights()
    names = model.vectorizer.get_feature_names_out()
    order = np.argsort(weights)
    metrics = {
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sklearn_version": sklearn.__version__,
        "model": {
            "algorithm": "MultinomialNB",
            "laplace_alpha": LAPLACE_ALPHA,
            "ngram_range": [1, 3],
            "vocabulary": len(names),
            **params,
            "search": search,
        },
        "scoring": {
            "weights": scoring.weights,
            "suspicious_threshold": scoring.suspicious_threshold,
            "phishing_threshold": scoring.phishing_threshold,
            "top_grid": weight_grid.head(10).round(4).to_dict("records"),
        },
        "dataset": {
            "read": counts,
            "used": {split: part["source"].value_counts().to_dict() for split, part in parts.items()},
        },
        "top_terms": {
            "phishing": [display_term(names[i]) for i in order[::-1][:40]],
            "legitimate": [display_term(names[i]) for i in order[:40]],
        },
        "evaluations": evaluations,
        "limitations": LIMITATIONS,
    }
    model_dir.mkdir(parents=True, exist_ok=True)
    model.save(model_dir / config.MODEL_FILE)
    scoring.save(model_dir / config.SCORING_FILE)
    (model_dir / config.METRICS_FILE).write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return metrics


def run(data_dir: Path, model_dir: Path) -> None:
    print("veri yükleniyor (birkaç dakika sürebilir)", flush=True)
    frame, counts = load_corpus(data_dir / "raw")
    metrics = train_from_frame(frame, counts, model_dir)
    for item in metrics["evaluations"]:
        print(f"{item['name']}: F1={item['f1']} recall={item['recall']} FPR={item['fpr']}")
