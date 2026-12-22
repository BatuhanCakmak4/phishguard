"""Download the public corpora. Every source and licence is described in docs/DATASET.md.

Sources whose licence rules out commercial use must stay out of training, because the trained model
is meant to be usable by companies.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import notices

SPAMASSASSIN = "https://spamassassin.apache.org/old/publiccorpus/"
NAZARIO = "https://monkey.org/~jose/phishing/"
ZENODO = "https://zenodo.org/api/records/8339691/files/{}/content"
OLTA_TR = "https://zenodo.org/api/records/19472163/files/{}/content"
HUGGING_FACE = "https://huggingface.co/datasets"
PHISHPLENS = "https://zenodo.org/api/records/23579138/files/PhishPLENS.zip/content"
FERB = "https://zenodo.org/api/records/20055767/files/ferb.csv/content"
MESSAGE_CORPUS = "https://github.com/cw-l/message-corpus"
MESSAGE_CORPUS_COMMIT = "c80f2aaaa8de95a00ccc7bffa8f61fe6c3c5502f"

FILES: dict[str, str] = {
    **{
        f"spamassassin/{n}": SPAMASSASSIN + n
        for n in ("20030228_easy_ham.tar.bz2", "20030228_easy_ham_2.tar.bz2", "20030228_hard_ham.tar.bz2")
    },
    **{
        f"nazario/{n}": NAZARIO + n
        for n in (
            "phishing0.mbox",
            "phishing1.mbox",
            "phishing2.mbox",
            "phishing3.mbox",
            *(f"phishing-{year}" for year in range(2015, 2026)),
        )
    },
    **{f"zenodo/{n}": ZENODO.format(n) for n in ("Enron.csv", "TREC_07.csv")},
    "phishplens/PhishPLENS.zip": PHISHPLENS,
    "ferb/ferb.csv": FERB,
    **{f"olta_tr/{n}": OLTA_TR.format(n) for n in ("legitimate.csv", "phishing.csv")},
    "turkphish/turkphish_v2.csv": f"{HUGGING_FACE}/OsmanCan/turkphish-v2/resolve/"
    "9e82e5835ace3e097b6af1ec99251b26f0b11330/turkphish_v2.csv",
    "generated_en/gpt.csv": f"{HUGGING_FACE}/Dizzzy0x00/LLMGen-Phishing-Email-Dataset/resolve/"
    "d717e5457b71cb44dd038dafe6a81cea5e0badab/GPT_Phishing_Email_dataset.csv",
    **{f"notices/{n}": url for n, url in notices.FILES.items()},
}
MD5 = {
    "zenodo/Enron.csv": "10489e0fdcc8af6fe62135c689367d40",
    "zenodo/TREC_07.csv": "e5a5ae0de1580965191cb32806dc0dae",
    "phishplens/PhishPLENS.zip": "fb52a20ae6de88d8fd0487874977bfc3",
    "ferb/ferb.csv": "30b98cd1d542272ef3b3e750569e8863",
    "olta_tr/legitimate.csv": "7f8ae5b70a8cdaaa06838d39bdd9c663",
    "olta_tr/phishing.csv": "422006159092ef69d129d1f3c9ec0032",
}


def _md5(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "md5").hexdigest()


def _fetch(url: str, target: Path, attempts: int = 4) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "phishguard-dataset-downloader"})
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=300) as response, target.open("wb") as out:
                shutil.copyfileobj(response, out)
            return
        except (TimeoutError, urllib.error.URLError):
            if attempt == attempts:
                raise
            time.sleep(5 * attempt)


def _checkout(url: str, commit: str, target: Path, folders: tuple[str, ...] = ()) -> None:
    """Fetch one fixed commit, so the experiment stays repeatable while the repository grows."""
    if target.exists():
        return

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(target), *args], check=True)

    subprocess.run(["git", "init", "-q", str(target)], check=True)
    if folders:
        git("remote", "add", "origin", url)
        git("sparse-checkout", "set", "--no-cone", *folders)
        git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit)
    else:
        git("fetch", "-q", "--depth", "1", url, commit)
    git("checkout", "-q", "FETCH_HEAD")


def download_all(data_dir: Path) -> None:
    raw = data_dir / "raw"
    for name, url in FILES.items():
        target = raw / name
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"indiriliyor: {name}", flush=True)
        partial = target.with_name(target.name + ".part")
        _fetch(url, partial)
        if name in MD5 and _md5(partial) != MD5[name]:
            partial.unlink()
            raise RuntimeError(f"MD5 doğrulaması başarısız: {name}")
        partial.rename(target)

    print("indiriliyor: message_corpus", flush=True)
    _checkout(MESSAGE_CORPUS, MESSAGE_CORPUS_COMMIT, raw / "message_corpus")
    for name, (url, commit, folders) in notices.REPOSITORIES.items():
        print(f"indiriliyor: {name} bildirim şablonları", flush=True)
        _checkout(url, commit, raw / "notices" / name, folders)
