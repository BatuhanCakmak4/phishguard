"""Load the raw corpora into one table of clean, labelled records."""

from __future__ import annotations

import csv
import re
import sys
import tarfile
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from ..content.preprocessing import compose, english_ratio, normalize, tokenize
from ..header.analyzer import analyze_headers
from ..parsing import parse_eml, parse_manual
from ..schemas import ParsedEmail
from ..url.analyzer import analyze_urls
from .grouping import minhash

PHISHING, LEGITIMATE = 1, 0
MIN_WORDS = 8
MIN_ENGLISH = 0.2

# Traces of how a corpus was collected (honeypot name, mailbox owner, company). Left in, the model would
# learn "this came from corpus X" instead of "this is phishing".
_ARTEFACTS = re.compile(
    r"\b(?:phishing\s*@\s*pot|phishing|pot|jose|nazario|monkey(?:\.org)?|"
    r"enron|ect|hou|vince|kaminski|ceas|spamassassin|taint)\b",
    re.I,
)
_MBOX_START = re.compile(rb"(?:\A|\n)From [^\n]*\d{4}[^\n]*\n(?=[!-9;-~]+:)")


def _record(email: ParsedEmail, source: str, label: int) -> dict | None:
    subject = " ".join(_ARTEFACTS.sub(" ", email.subject).split())
    body = _ARTEFACTS.sub(" ", email.body)
    text = compose(subject, body)
    words = tokenize(normalize(text))
    if len(words) < MIN_WORDS:
        return {"source": source, "skip": "short"}
    if english_ratio(words) < MIN_ENGLISH:
        return {"source": source, "skip": "language"}
    url, header = analyze_urls(email.links), analyze_headers(email)
    return {
        "source": source,
        "label": label,
        "text": text,
        "skip": None,
        "url_score": url.score if url.available else None,
        "header_score": header.score if header.available else None,
        "signature": minhash(words),
    }


def _raw_job(job: tuple[bytes | Path, str, int]) -> dict | None:
    raw, source, label = job
    data = raw.read_bytes() if isinstance(raw, Path) else raw
    if b"FOLDER INTERNAL DATA" in data[:2000]:
        return None
    return _record(parse_eml(data), source, label)


def _csv_job(job: tuple[str, str, str, str, int]) -> dict | None:
    subject, body, sender, source, label = job
    return _record(parse_manual(subject, body, sender), source, label)


def _mbox(path: Path) -> Iterator[bytes]:
    data = path.read_bytes()
    starts = [m.end() for m in _MBOX_START.finditer(data)]
    ends = [m.start() for m in _MBOX_START.finditer(data)][1:] + [len(data)]
    for start, end in zip(starts, ends, strict=True):
        yield data[start:end]


def _raw_jobs(raw: Path) -> Iterator[tuple[bytes | Path, str, int]]:
    for path in sorted((raw / "phishing_pot" / "email").glob("*.eml")):
        yield path, "phishing_pot", PHISHING
    for path in sorted((raw / "nazario").iterdir()):
        recent = path.name in ("phishing-2024", "phishing-2025")
        for message in _mbox(path):
            yield message, "nazario_2024_2025" if recent else "nazario", PHISHING
    # Optional: your own recent legitimate mail, exported as .eml. It never leaves the machine.
    for path in sorted((raw / "my_legitimate").glob("*.eml")):
        yield path, "my_legitimate", LEGITIMATE
    for path in sorted((raw / "spamassassin").glob("*.tar.bz2")):
        # Members are read in memory: nothing from the archive is written to disk.
        with tarfile.open(path) as archive:
            for member in archive:
                if member.isfile() and not member.name.endswith("cmds"):
                    yield archive.extractfile(member).read(), "spamassassin_ham", LEGITIMATE


def _csv_jobs(raw: Path) -> Iterator[tuple[str, str, str, str, int]]:
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
    for name, source in (
        ("Enron.csv", "enron_ham"),
        ("CEAS_08.csv", "ceas08_ham"),
        ("TREC_07.csv", "trec07_ham"),
    ):
        frame = pd.read_csv(raw / "zenodo" / name, keep_default_na=False, dtype=str)
        # Only the legitimate class is used: "1" in these files means spam, not phishing.
        for row in frame[frame["label"] == "0"].itertuples():
            yield row.subject, row.body, getattr(row, "sender", ""), source, LEGITIMATE


def load_corpus(raw: Path) -> tuple[pd.DataFrame, dict[str, dict[str, int]]]:
    """Return usable records and, per source, how many messages were read and skipped."""
    with ProcessPoolExecutor() as pool:
        records = [
            r
            for r in (
                *pool.map(_raw_job, _raw_jobs(raw), chunksize=64),
                *pool.map(_csv_job, _csv_jobs(raw), chunksize=256),
            )
            if r
        ]
    counts: dict[str, dict[str, int]] = {}
    for record in records:
        entry = counts.setdefault(record["source"], {"read": 0, "short": 0, "language": 0})
        entry["read"] += 1
        if record["skip"]:
            entry[record["skip"]] += 1
    frame = pd.DataFrame([r for r in records if not r["skip"]]).drop(columns="skip")
    return frame, counts
