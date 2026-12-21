"""Leakage-free splits: whole near-duplicate groups are assigned, never single messages."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .grouping import group_near_duplicates

EXTERNAL_SOURCES = ("nazario_2024_2025", "trec07_ham")
MAX_COPIES_IN_TRAINING = 3


def assign_splits(frame: pd.DataFrame, max_per_source: int, seed: int) -> pd.DataFrame:
    """Add ``group`` and ``split`` columns (train/validation/test = 70/15/15, plus external).

    External sources are never used for fitting or tuning. Outside training only one message
    per group is kept, so a campaign sent 500 times counts once in the metrics.
    """
    frame = frame.reset_index(drop=True).copy()
    frame["group"] = group_near_duplicates(list(frame["signature"]))
    labels_per_group = frame.groupby("group")["label"].transform("nunique")
    frame = frame[labels_per_group == 1]
    frame = frame.sample(frac=1.0, random_state=seed)

    is_external = frame["source"].isin(EXTERNAL_SOURCES)
    internal_groups = set(frame.loc[~is_external, "group"])
    rng = np.random.default_rng(seed)
    split: dict[int, str] = {}
    first_source = frame[~is_external].groupby("group")["source"].min()
    for _, groups in first_source.groupby(first_source):
        ids = rng.permutation(groups.index.to_numpy())[:max_per_source]
        train_end, validation_end = int(len(ids) * 0.70), int(len(ids) * 0.85)
        split |= dict.fromkeys(ids[:train_end], "train")
        split |= dict.fromkeys(ids[train_end:validation_end], "validation")
        split |= dict.fromkeys(ids[validation_end:], "test")

    frame["split"] = frame["group"].map(split)
    external = is_external & ~frame["group"].isin(internal_groups)
    frame.loc[is_external, "split"] = None
    frame.loc[external, "split"] = "external"
    frame = frame.dropna(subset=["split"])
    copy_number = frame.groupby("group").cumcount()
    limit = np.where(frame["split"] == "train", MAX_COPIES_IN_TRAINING, 1)
    return frame[copy_number < limit].reset_index(drop=True)
