"""Load the raw corpora into one table of clean, labelled records."""

from __future__ import annotations

import csv
import io
import re
import sys
import tarfile
import zipfile
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from ..content.preprocessing import compose, detect_language, normalize, tokenize
from ..header.analyzer import analyze_headers
from ..parsing import parse_eml, parse_manual
from ..schemas import ParsedEmail
from ..url.analyzer import analyze_urls
from .grouping import minhash
from .notices import load_notices

PHISHING, LEGITIMATE = 1, 0
# Products whose notices are only used in the final test: does the model cope with unseen senders?
EXTERNAL_PRODUCTS = ("mastodon", "gitea", "pretix", "zulip")
# Recent attacks count more in training, and the last year is only used in the final test.
NAZARIO_SOURCES = {f"phishing-{year}": "nazario_recent" for year in range(2020, 2025)} | {
    "phishing-2025": "nazario_2025"
}
MIN_WORDS = 8
MIN_LANGUAGE = 0.2

# Traces of how a corpus was collected (honeypot name, mailbox owner, company). Left in, the model would
# learn "this came from corpus X" instead of "this is phishing".
_ARTEFACTS = re.compile(
    r"\b(?:phishing|jose|nazario|monkey(?:\.org)?|"
    r"enron|ect|hou|vince|kaminski|spamassassin|taint)\b",
    re.I,
)
# The same for text that people did not type into a mail client: product names in templates, field
# labels and unfilled slots left by language models, and the awareness-training vocabulary that the
# generated Turkish set uses mostly in its legitimate half.
_TEMPLATE_ARTEFACTS = re.compile(
    r"\[\[\w+\]\]|\(tm\)|"
    r"\b(?:powered by )?(?:discourse|prestashop|"
    r"keycloak|postmark|magento|woocommerce|edx|sentry|odoo|sendwithus|mjml)\b"
    r"(?: tarafından\s+desteklenmektedir)?|"
    r"\b(?:mitchell admin|brandon freeman|marc demo|azure interior|yourcompany|"
    r"awesome (?:co|inc)|company name)\b|"
    r"\b(?:subject|konu|sender|from|to|date|gönderen|tarih):|"
    r"\b(?:eğitim|farkındalık|oltalama|phishing|siber|training|simülasyon)\w*|"
    r"\[[^\]\n]{1,40}\](?!\()|\*\*|^-{2,}|^#+",
    re.I | re.M,
)
# FERB plays in one London council. Its places, projects and people would become signs of phishing.
_FERB_SETTING = re.compile(
    r"\b(?:london borough of camden|camden|london|hs2|euston|chalcots|highline|wates|agilisys|"
    r"highgate(?: newtown)?|west end|dobson court|cil|community infrastructure levy|local plan|cllr|"
    r"councillor|council|borough|s151|raj patel)\b",
    re.I,
)
# Every list mail has such a closing line, so it must not count as a sign of phishing.
_OPT_OUT = re.compile(
    r"if you no longer wish to receive.{0,120}?(?:clicking\s+here\.?|$)|to unsubscribe click\s+here",
    re.I | re.S,
)
# message-corpus replaces the recipient with "redacted" and writes links in a form nobody can click.
_REDACTED = re.compile(r"redacted(?:@redacted\.com)?", re.I)
# It holds every kind of unwanted mail. Only messages that lean on an account, a payment, a parcel or
# a prize are taken; a plain advert is spam, not phishing.
_SCAM = re.compile(
    r"\b(?:account|storage|password|verify|verification|payment|billing|invoice|subscription|renew\w*|"
    r"suspend\w*|blocked|locked|expire[sd]?|delivery|package|parcel|refund|sign[- ]?in|log[- ]?in|"
    r"security alert|you(?:'ve| have) (?:won|been selected)|winner|claim your|beneficiary)\b",
    re.I,
)
_ADVERT = re.compile(
    r"\b(?:doctors?|dr|pills?|stamina|weight|diabetes|prostate|erect\w*|pain|neuropathy|natural|"
    r"wellness|health|smart band|% off)\b",
    re.I,
)
_LINK = re.compile(r"(?:https?://|www\.)[^\s)\]>\"]*", re.I)
_MBOX_START = re.compile(rb"(?:\A|\n)From [^\n]*\d{4}[^\n]*\n(?=[!-9;-~]+:)")


def _record(
    email: ParsedEmail, source: str, label: int, language: str = "en", template: bool = False
) -> dict | None:
    """Clean one message; skip it when it is not in ``language``.

    ``template`` marks generated or template text. Its links are invented, so they get no score.
    """
    subject = " ".join(_ARTEFACTS.sub(" ", email.subject).split())
    body = email.body
    if template:
        # Links first: a word removed from inside a link would leave its pieces behind as text.
        body = _TEMPLATE_ARTEFACTS.sub(" ", _LINK.sub("https://example.com", body))
    body = _ARTEFACTS.sub(" ", body)
    text = compose(subject, body)
    words = tokenize(normalize(text))
    if len(words) < MIN_WORDS:
        return {"source": source, "skip": "short"}
    if detect_language(words, MIN_LANGUAGE) != language:
        return {"source": source, "skip": "language"}
    url = analyze_urls([] if template else email.links)
    header = analyze_headers(email)
    return {
        "source": source,
        "label": label,
        "language": language,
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


def _message_corpus_job(path: Path) -> dict | None:
    """Keep the scams of message-corpus. Defanged links are made whole again: the URL rules need them."""
    data = path.read_bytes().replace(b"hxxp", b"http").replace(b"[.]", b".")
    email = parse_eml(data)
    text = f"{email.subject}\n{email.body}"
    if not _SCAM.search(text) or len(_ADVERT.findall(text)) >= 2:
        return {"source": "message_corpus", "skip": "advert"}
    email.subject = _REDACTED.sub(" ", email.subject)
    email.body = _OPT_OUT.sub(" ", _REDACTED.sub(" ", email.body))
    return _record(email, "message_corpus", PHISHING)


def _csv_job(job: tuple[str, str, str, str, int]) -> dict | None:
    subject, body, sender, source, label = job
    return _record(parse_manual(subject, body, sender), source, label)


def _template_job(job: tuple[str, str, int, str]) -> dict | None:
    text, source, label, language = job
    return _record(ParsedEmail(body=text), source, label, language, template=True)


def _mbox(path: Path) -> Iterator[bytes]:
    data = path.read_bytes()
    starts = [m.end() for m in _MBOX_START.finditer(data)]
    ends = [m.start() for m in _MBOX_START.finditer(data)][1:] + [len(data)]
    for start, end in zip(starts, ends, strict=True):
        yield data[start:end]


def _raw_jobs(raw: Path) -> Iterator[tuple[bytes | Path, str, int]]:
    for path in sorted((raw / "nazario").iterdir()):
        for message in _mbox(path):
            yield message, NAZARIO_SOURCES.get(path.name, "nazario"), PHISHING
    # University mail of 2022-2026, modern on both sides. Mail that is only spam is left out.
    with zipfile.ZipFile(raw / "phishplens" / "PhishPLENS.zip") as archive:
        for part in ("university", "private"):
            labels = pd.read_csv(io.BytesIO(archive.read(f"{part}/labels_{part}.csv")), dtype=str)
            for row in labels[labels["language"] == "en"].itertuples():
                if row.classification in ("phishing", "ham"):
                    label = PHISHING if row.classification == "phishing" else LEGITIMATE
                    yield archive.read(f"{part}/EN/{row.file}"), f"phishplens_{row.classification}", label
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
        ("TREC_07.csv", "trec07_ham"),
    ):
        frame = pd.read_csv(raw / "zenodo" / name, keep_default_na=False, dtype=str)
        # Only the legitimate class is used: "1" in these files means spam, not phishing.
        for row in frame[frame["label"] == "0"].itertuples():
            yield row.subject, row.body, getattr(row, "sender", ""), source, LEGITIMATE


def _template_jobs(raw: Path) -> Iterator[tuple[str, str, int, str]]:
    for product, language, text in load_notices(raw / "notices"):
        kind = "other_notices" if product in EXTERNAL_PRODUCTS else "notices"
        yield text, f"{kind}_{language}", LEGITIMATE, language
    for name, label in (("legitimate", LEGITIMATE), ("phishing", PHISHING)):
        frame = pd.read_csv(raw / "olta_tr" / f"{name}.csv", keep_default_na=False, dtype=str)
        for text in frame["email_with_url"]:
            yield text, f"olta_tr_{'ham' if label == LEGITIMATE else 'phishing'}", label, "tr"
    frame = pd.read_csv(raw / "turkphish" / "turkphish_v2.csv", keep_default_na=False, dtype=str)
    for row in frame.itertuples():
        text = f"{row.konu}\n{row.icerik}".replace("[URL]", "https://example.com")
        label = LEGITIMATE if row.kategori == "Guvenilir" else PHISHING
        yield text, f"turkphish_{'ham' if label == LEGITIMATE else 'phishing'}", label, "tr"
    frame = pd.read_csv(raw / "generated_en" / "gpt.csv", keep_default_na=False, dtype=str)
    for row in frame.itertuples():
        label = int(row.label)
        yield row.content, f"generated_en_{'ham' if label == LEGITIMATE else 'phishing'}", label, "en"
    frame = pd.read_csv(raw / "ferb" / "ferb.csv", keep_default_na=False, dtype=str)
    for row in frame.itertuples():
        label = int(row.label)
        text = _FERB_SETTING.sub(" ", f"{row.subject}\n{row.body}")
        yield text, f"ferb_{'ham' if label == LEGITIMATE else 'phishing'}", label, "en"


def load_corpus(raw: Path) -> tuple[pd.DataFrame, dict[str, dict[str, int]]]:
    """Return usable records and, per source, how many messages were read and skipped."""
    with ProcessPoolExecutor() as pool:
        records = [
            r
            for r in (
                *pool.map(_raw_job, _raw_jobs(raw), chunksize=64),
                *pool.map(
                    _message_corpus_job, sorted((raw / "message_corpus").glob("submissions/email/*/*/*.eml"))
                ),
                *pool.map(_csv_job, _csv_jobs(raw), chunksize=256),
                *pool.map(_template_job, _template_jobs(raw), chunksize=256),
            )
            if r
        ]
    counts: dict[str, dict[str, int]] = {}
    for record in records:
        entry = counts.setdefault(record["source"], {"read": 0, "short": 0, "language": 0, "advert": 0})
        entry["read"] += 1
        if record["skip"]:
            entry[record["skip"]] += 1
    frame = pd.DataFrame([r for r in records if not r["skip"]]).drop(columns="skip")
    return frame, counts
