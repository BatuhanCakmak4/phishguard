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

from .. import config
from ..content.analyzer import is_supported
from ..content.model import LAPLACE_ALPHA, ContentModel, display_term
from ..data.corpus import load_corpus
from ..data.split import assign_splits, source_kind
from .evaluate import evaluate
from .tune import PHISHING_MAX_FPR, group_names, guarded_threshold, hybrid_scores, tune

MAX_GROUPS_PER_SOURCE = 4_000
# Real attacks of the last few years. There are few of them, so they may count more than old ones.
RECENT_PHISHING = ("message_corpus", "nazario_recent")
GRIDS = {
    # A notice weight of 30 or 40 added 0.2 points of validation recall at most, but flagged several times
    # as much ordinary mail.
    "en": {"min_df": [5], "max_features": [100_000], "notice_weight": [20], "recent_weight": [4]},
    "tr": {"min_df": [2, 5], "max_features": [100_000], "notice_weight": [5, 10]},
}
LANGUAGE_NAMES = {"en": "İngilizce", "tr": "Türkçe"}
LIMITATIONS = [
    "İçerik modeli yalnızca İngilizce ve Türkçe bilir. Diğer dillerde metin skora katılmaz.",
    "Türkçe model, yapay zekâ ile üretilmiş e-postalar ve gerçek bildirim şablonlarıyla eğitildi. Açık "
    "ve etiketli gerçek Türkçe phishing verisi bulunamadı. Bu yüzden Türkçe recall gerçek saldırılarda "
    "bu tablodakinden düşük olabilir.",
    "Güncel meşru bildirimler açık kaynak ürünlerin e-posta şablonlarından gelir. Bankaların, kargo "
    "şirketlerinin ve büyük mağazaların gerçek e-postaları açık veri olarak bulunmadığı için ölçülemedi.",
    "Meşru veri setlerinde SPF/DKIM/DMARC sonucu neredeyse yok. Başlık modülünün yanlış pozitif "
    "oranı bu yüzden gerçek posta kutusunda ayrıca ölçülmelidir.",
    "Risk skoru doğrulanmış bir olasılık değildir.",
]


def _fit(
    train: pd.DataFrame, validation: pd.DataFrame, language: str, params: dict
) -> tuple[dict, ContentModel]:
    """Train one candidate. Its quality is the recall it reaches within the false positive limits."""
    options = dict(params)
    notice = (train["source"].map(source_kind) == "notice").to_numpy()
    recent = train["source"].isin(RECENT_PHISHING).to_numpy()
    weights = np.where(notice, float(options.pop("notice_weight", 1)), 1.0)
    weights = np.where(recent, float(options.pop("recent_weight", 1)), weights)
    model = ContentModel.train(
        train["text"].tolist(), train["label"].tolist(), weights, language=language, **options
    )
    texts, truth = validation["text"].tolist(), validation["label"].to_numpy()
    odds = model.log_odds(texts)
    threshold = guarded_threshold(odds, truth, group_names(validation), PHISHING_MAX_FPR)
    model.fit_scale(texts, truth, threshold)
    return params | {"recall": round(float(np.mean(odds[truth == 1] > threshold)), 5)}, model


def _select(
    train: pd.DataFrame, validation: pd.DataFrame, language: str, grid: dict
) -> tuple[ContentModel, dict]:
    options = [dict(zip(grid, values, strict=True)) for values in product(*grid.values())]
    results = Parallel(n_jobs=min(3, len(options)))(
        delayed(_fit)(train, validation, language, option) for option in options
    )
    best, model = max(results, key=lambda r: r[0]["recall"])
    return model, {k: best[k] for k in grid} | {"search": [r[0] for r in results]}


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


def _top_terms(model: ContentModel) -> dict[str, list[str]]:
    names = model.vectorizer.get_feature_names_out()
    order = np.argsort(model.term_weights())
    return {
        "phishing": [display_term(names[i]) for i in order[::-1][:40]],
        "legitimate": [display_term(names[i]) for i in order[:40]],
    }


def train_from_frame(
    frame: pd.DataFrame,
    counts: dict,
    model_dir: Path,
    max_groups: int = MAX_GROUPS_PER_SOURCE,
    grid: dict | None = None,
) -> dict:
    models, settings, parts, tables = {}, {}, {}, []
    for language, own in frame.groupby("language"):
        data = assign_splits(own, max_groups, config.RANDOM_SEED)
        parts[language] = {name: part.reset_index(drop=True) for name, part in data.groupby("split")}
        train, validation = parts[language]["train"], parts[language]["validation"]
        models[language], settings[language] = _select(train, validation, language, grid or GRIDS[language])
        tables.append((score_table(models[language], validation), validation))
    scoring, weight_grid = tune(
        pd.concat([scores for scores, _ in tables], ignore_index=True),
        np.concatenate([part["label"].to_numpy() for _, part in tables]),
        np.concatenate([group_names(part) for _, part in tables]),
    )

    # The test and external sets are touched only from here on.
    evaluations = []

    def report(model: ContentModel, part: pd.DataFrame, title: str) -> None:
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

    for language, split in parts.items():
        report(models[language], split["test"], f"{LANGUAGE_NAMES[language]} test")
        if "external" in split:
            report(models[language], split["external"], f"{LANGUAGE_NAMES[language]} harici kaynak")

    metrics = {
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sklearn_version": sklearn.__version__,
        "models": {
            language: {
                "algorithm": "MultinomialNB",
                "laplace_alpha": LAPLACE_ALPHA,
                "ngram_range": [1, 3],
                "vocabulary": len(model.vectorizer.vocabulary_),
                **settings[language],
                "top_terms": _top_terms(model),
            }
            for language, model in models.items()
        },
        "scoring": {
            "weights": scoring.weights,
            "suspicious_threshold": scoring.suspicious_threshold,
            "phishing_threshold": scoring.phishing_threshold,
            "top_grid": weight_grid.head(10).round(4).to_dict("records"),
        },
        "dataset": {
            "read": counts,
            "used": {
                language: {name: part["source"].value_counts().to_dict() for name, part in split.items()}
                for language, split in parts.items()
            },
        },
        "evaluations": evaluations,
        "limitations": LIMITATIONS,
    }
    model_dir.mkdir(parents=True, exist_ok=True)
    for language, model in models.items():
        model.save(model_dir / config.MODEL_FILES[language])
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
