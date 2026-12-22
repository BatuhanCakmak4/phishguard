"""Generate the parts of the Chrome extension that come from the Python project.

    python scripts/build_extension.py

Run it after training a model or changing a rule table, a pattern or a shared dashboard file.
tests/test_extension_engine.py fails when the generated files are out of date.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import tldextract

from phishguard import config
from phishguard.content import analyzer as content
from phishguard.content import cues, preprocessing
from phishguard.content.model import ContentModel
from phishguard.header import analyzer as header
from phishguard.scoring.hybrid import ScoringConfig
from phishguard.url import analyzer as url
from phishguard.url import brands, extractor

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src" / "phishguard" / "api" / "static"
SHARED = ("i18n.js", "report.js", "view.js", "style.css", "icon.svg")

# JavaScript's \w, \d, \s and \b differ from Python's outside ASCII, so they are spelled out.
_WORD = r"\p{L}\p{N}_"
_CLASS = {"w": _WORD, "d": r"\p{Nd}", "s": r"\t-\r\x1c-\x20\x85\p{Z}"}
_LETTERS_ONLY = r"[^\W\d_]"


def to_js(pattern: re.Pattern[str]) -> list[str]:
    """Translate a Python pattern to [source, flags] for a JavaScript RegExp with the u flag."""
    source, out, i, in_class = pattern.pattern, [], 0, False
    ignore_case, verbose = bool(pattern.flags & re.I), bool(pattern.flags & re.X)
    while i < len(source):
        char = source[i]
        if not in_class and source.startswith(_LETTERS_ONLY, i):
            out.append(r"[\p{L}\p{Nl}\p{No}]")
            i += len(_LETTERS_ONLY)
            continue
        if char == "\\":
            code = source[i + 1]
            i += 2
            if code in _CLASS:
                out.append(_CLASS[code] if in_class else f"[{_CLASS[code]}]")
            elif code.lower() in _CLASS and not in_class:
                out.append(f"[^{_CLASS[code.lower()]}]")
            elif code == "b" and not in_class:
                out.append(f"(?:(?<=[{_WORD}])(?![{_WORD}])|(?<![{_WORD}])(?=[{_WORD}]))")
            elif code == "u":
                out.append(f"\\u{source[i : i + 4]}")
                i += 4
            elif code in "nrt" or code in "\\^$.*+?()[]{}|/" or (code == "-" and in_class):
                out.append("\\" + code)
            elif not code.isalnum():
                out.append(code)
            else:
                raise ValueError(f"Cannot translate \\{code} in {source!r}")
            continue
        if verbose and not in_class and char.isspace():
            pass
        elif verbose and not in_class and char == "#":
            raise ValueError("Comments in verbose patterns are not supported")
        elif char == "[" and in_class:
            out.append("\\[")
        elif char == "[":
            in_class = True
            out.append(char)
            if source[i + 1] == "^":
                out.append("^")
                i += 1
        elif char == "]" and in_class:
            in_class = False
            out.append(char)
        elif in_class and char in "{}()|/":
            out.append("\\" + char)
        elif ignore_case and char in "iıİ" and (not in_class or source[i + 1] != "-"):
            # Python matches the Turkish dotted and dotless i with each other here.
            out.append("iıİ" if in_class else "[iıİ]")
        elif ignore_case and in_class and source.startswith("a-z", i):
            out.append("a-zıİ")
            i += 2
        else:
            out.append(char)
        i += 1
    return ["".join(out), "iu" if ignore_case else "u"]


def build_rules() -> dict:
    extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)
    return {
        "scoring": json.loads((config.MODEL_DIR / config.SCORING_FILE).read_text(encoding="utf-8")),
        "limits": {
            "maxTextChars": config.MAX_TEXT_CHARS,
            "maxUrls": config.MAX_URLS,
            "minCoverage": content.MIN_COVERAGE,
            "minKnownWords": content.MIN_KNOWN_WORDS,
            "shortText": content.SHORT_TEXT,
            "minLanguageRatio": preprocessing.MIN_LANGUAGE_RATIO,
            "footerWindow": preprocessing._FOOTER_WINDOW,
            "turkishPrefix": preprocessing.TURKISH_PREFIX,
        },
        "patterns": {
            "invisible": to_js(preprocessing._INVISIBLE),
            "normalizeUrl": to_js(preprocessing._URL),
            "normalizeEmail": to_js(preprocessing._EMAIL),
            "money": to_js(preprocessing._MONEY),
            "number": to_js(preprocessing._NUMBER),
            "footer": to_js(preprocessing._FOOTER),
            "turkishLetters": to_js(preprocessing._TURKISH_LETTERS),
            "turkishEnding": to_js(preprocessing._TURKISH_ENDING),
            "token": to_js(preprocessing._TOKEN),
            "urlInText": to_js(extractor._URL),
            "sensitive": to_js(url._SENSITIVE),
            "domainInText": to_js(url._DOMAIN_IN_TEXT),
            "redirect": to_js(url._REDIRECT),
            "dangerousExtension": to_js(url._DANGEROUS_EXT),
            "email": to_js(header._EMAIL),
            "auth": to_js(header._AUTH),
        },
        "placeholders": preprocessing.PLACEHOLDER_LABELS,
        "stopwords": sorted(preprocessing._STOPWORDS),
        "turkishWords": sorted(preprocessing._TURKISH_WORDS),
        "cues": [{"code": c, "title": t, "pattern": to_js(p)} for c, t, p in cues.CUES],
        "homoglyphs": {chr(k): v for k, v in url._HOMOGLYPHS.items()},
        "freeMail": sorted(header._FREE_MAIL),
        "authPoints": {f"{m}:{v}": points for (m, v), points in header._FAIL_POINTS.items()},
        "brands": brands.BRANDS,
        "ownSites": sorted(url._OWN_SITES),
        "shorteners": sorted(brands.SHORTENERS),
        "riskyTlds": sorted(brands.RISKY_TLDS),
        "suffixes": sorted(extract.tlds),
    }


def build_model(model: ContentModel) -> dict:
    nb = model.nb
    return {
        "language": model.language,
        "slope": model.slope,
        "intercept": model.intercept,
        "bias": float(nb.class_log_prior_[1] - nb.class_log_prior_[0]),
        "ngramMax": model.vectorizer.ngram_range[1],
        "terms": "\n".join(model.vectorizer.get_feature_names_out()),
        "idf": [float(f"{v:.6g}") for v in model.vectorizer.idf_],
        "weights": [float(f"{v:.6g}") for v in model.term_weights()],
    }


def build(target: Path) -> None:
    ScoringConfig.load(config.MODEL_DIR / config.SCORING_FILE)  # fail early on a broken file
    (target / "data").mkdir(parents=True, exist_ok=True)
    (target / "shared").mkdir(exist_ok=True)
    compact = {"ensure_ascii": False, "separators": (",", ":")}
    for language, name in config.MODEL_FILES.items():
        model = build_model(ContentModel.load(config.MODEL_DIR / name))
        path = target / "data" / f"model-{language}.json"
        path.write_text(json.dumps(model, **compact) + "\n", encoding="utf-8")
    rules = json.dumps(build_rules(), ensure_ascii=False, indent=1)
    # A module, because a service worker can import it without waiting.
    text = f"// Generated by scripts/build_extension.py. Do not edit.\nexport default {rules};\n"
    (target / "data" / "rules.js").write_text(text, encoding="utf-8")
    for name in SHARED:
        shutil.copyfile(STATIC / name, target / "shared" / name)


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "extension")
