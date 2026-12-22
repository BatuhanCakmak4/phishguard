"""Genuine notification e-mails, taken from the templates of open-source products.

Public e-mail corpora with modern legitimate mail do not exist, because such mail is private.
The templates behind it are public, though: these are the texts that Discourse, PrestaShop or
Mastodon really send for a new sign-in, a password reset or a shipped order, in English and in
Turkish, written and translated by people.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Iterator
from pathlib import Path

GITHUB = "https://raw.githubusercontent.com"
_KEYCLOAK = f"{GITHUB}/keycloak/keycloak/8c30b4ee9b8ff391495b35e3b08e2f56c1528316/themes/src/main"
_KEYCLOAK_FILE = "theme/base/email/messages/messages"
_MASTODON = f"{GITHUB}/mastodon/mastodon/59aeb220171d391691d5f671b3f47e8e70ec5dc9/config/locales"
_DISCOURSE = f"{GITHUB}/discourse/discourse/bad31b6eb618556ed5af344846d6c267dae7c643/config/locales"
_GITEA = f"{GITHUB}/go-gitea/gitea/128e34d8ab858968bf436d925c42cda6bd7d436d/options/locale"
_PRETIX = f"{GITHUB}/pretix/pretix/b73cea601ad6fdefaea0c42937e35ca5ba82f7f7/src/pretix/locale"

FILES = {
    "discourse.en.yml": f"{_DISCOURSE}/server.en.yml",
    "discourse.tr.yml": f"{_DISCOURSE}/server.tr_TR.yml",
    "keycloak.en.properties": f"{_KEYCLOAK}/resources/{_KEYCLOAK_FILE}_en.properties",
    "keycloak.tr.properties": f"{_KEYCLOAK}/resources-community/{_KEYCLOAK_FILE}_tr.properties",
    "mastodon.en.yml": f"{_MASTODON}/en.yml",
    "mastodon.tr.yml": f"{_MASTODON}/tr.yml",
    "mastodon_devise.en.yml": f"{_MASTODON}/devise.en.yml",
    "mastodon_devise.tr.yml": f"{_MASTODON}/devise.tr.yml",
    "gitea.en.json": f"{_GITEA}/locale_en-US.json",
    "gitea.tr.json": f"{_GITEA}/locale_tr-TR.json",
    "pretix.tr.po": f"{_PRETIX}/tr/LC_MESSAGES/django.po",
}
# name -> (repository, commit, folders to check out)
REPOSITORIES = {
    "prestashop": (
        "https://github.com/PrestaShop/TranslationFiles",
        "01f5449b162f112eba05b924769636d30c7873b9",
        ("1.6/en", "1.6/tr"),
    ),
    "postmark": (
        "https://github.com/ActiveCampaign/postmark-templates",
        "fa73527acb4eb59cf673a54572d213e908f1515c",
        ("templates/basic",),
    ),
    "magento": (
        "https://github.com/magento/magento2",
        "8a698c4f04050078bc73ee03877dc550e8522191",
        ("app/code/Magento/*/view/frontend/email",),
    ),
    "woocommerce": (
        "https://github.com/woocommerce/woocommerce",
        "87eec1fbceb3a333ba51cfc5880baf0dad588e41",
        ("plugins/woocommerce/templates/emails",),
    ),
    "edx": (
        "https://github.com/openedx/edx-platform",
        "ff4012432a9b9ebaa4c3913948651435b2e95eb2",
        ("common/templates/student/edx_ace", "lms/templates/instructor/edx_ace", "lms/templates/emails"),
    ),
    "sentry": (
        "https://github.com/getsentry/sentry",
        "d22c475e893a847c1a3509418103e1a3c8d76ad2",
        ("src/sentry/templates/sentry/emails",),
    ),
    "zulip": (
        "https://github.com/zulip/zulip",
        "430daf048804d0c2007fb2e5aed28ef3d80f1a09",
        ("templates/zerver/emails",),
    ),
    "odoo": (
        "https://github.com/odoo/odoo",
        "a01869aaa7a28d94880ef16e344a08c03d3bfdbc",
        ("addons/*/i18n/tr.po",),
    ),
    "sendwithus": (
        "https://github.com/sendwithus/templates",
        "f555e49038ed9ac05a39bf7048a73616f69680ac",
        ("templates",),
    ),
    "mjml": (
        "https://github.com/mjmlio/email-templates",
        "a7230b13086c1746524839768fe0bc15a897d960",
        ("templates",),
    ),
}
# product -> which files hold one message each
TEMPLATE_FILES = {
    "postmark": "content.txt",
    "magento": "*.html",
    "woocommerce": "*.php",
    "edx": "*.txt",
    "sentry": "*.txt",
    "zulip": "*.txt",
    "sendwithus": "*.html",
    "mjml": "*.mjml",
}

_PLACEHOLDER = re.compile(
    r"%?\{\{?\s*#?/?(?P<a>[\w.\-]*)\s*\}?\}|%\((?P<b>\w+)\)[sd]|\$\{(?P<c>\w+)\}|%(?:\[\d+\])?(?P<d>[sd])\b"
)
_CODE = re.compile(
    r"<\?php.*?(?:\?>|\Z)|<%.*?%>|\{%.*?%\}|\$\{_\(.*?\)(?:\.format\([^\n]*\))?\}|\{\{.*?\}\}|^\s*%.*?$",
    re.S | re.M,
)
_VARIABLE = re.compile(r"\{\{\{?\s*#?/?([\w.]+)\s*(?:\|[^}]*)?\}?\}\}")
_MAGENTO_VARIABLE = re.compile(r"%[a-z_]{3,}")
_COMMENT = re.compile(
    r"\{#.*?#\}|/\*.*?\*/|<!--(?!@subject).*?-->|<(?P<x>style|mj-style|mj-attributes|title)\b.*?</(?P=x)>",
    re.S,
)
_QUOTED = re.compile(r"""(["'])((?:\\.|(?!\1).)*)\1""", re.S)
_TAG = re.compile(r"<[^>]+>")


def _fill(match: re.Match) -> str:
    name = next((g for g in match.groups() if g is not None), "").lower()
    if re.search(r"url|link|href|path", name):
        return "https://example.com/x"
    if re.search(r"date|time|expir|hour|day|minute|count|total|price|amount|number|code|_id$|^id_", name):
        return "12"
    return ""


def clean(text: str) -> str:
    """Fill in or drop template variables and remove markup, leaving what a reader would see."""
    text = _TAG.sub(" ", html.unescape(_PLACEHOLDER.sub(_fill, text)))
    text = re.sub(r"[ \t]+", " ", re.sub(r"[*_=#>|~\-]{2,}|[*#>|]", " ", text))
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def _translated(match: re.Match) -> str:
    """Program code inside a template: keep the sentences it prints, drop everything else."""
    code = match.group(0)
    if re.search(r"trans\b|_\(|__\(|_e\(|_x\(|_n\(", code):
        sentences = [text for _, text in _QUOTED.findall(code) if " " in text.strip() and "$" not in text]
        return _MAGENTO_VARIABLE.sub("", "\n".join(sentences))
    variable = _VARIABLE.fullmatch(code)
    return f"{{{variable.group(1)}}}" if variable else ""


def template_text(source: str) -> str:
    return clean(_CODE.sub(_translated, _COMMENT.sub("", source)))


def _strings(node: object) -> Iterator[str]:
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, str):
        yield node


def _discourse(node: object) -> Iterator[str]:
    if isinstance(node, dict):
        body = node.get("text_body_template")
        if isinstance(body, str):
            yield f"{node.get('subject_template') or ''}\n{body}"
        for value in node.values():
            yield from _discourse(value)


def _mailer(sections: dict) -> Iterator[str]:
    """One message per entry of a Rails mailer: subject, title, explanation and closing lines."""
    for section in sections.values():
        if isinstance(section, dict) and "subject" in section:
            ordered = {"subject": section["subject"]} | section
            yield "\n".join(dict.fromkeys(_strings(ordered)))


def _keycloak(path: Path) -> Iterator[str]:
    entries = dict(
        line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines() if "=" in line
    )
    for key, body in entries.items():
        if key.endswith("Body"):
            subject = entries.get(key.removesuffix("Body") + "Subject", "")
            yield f"{subject}\n{body}".replace("\\n", "\n").replace("''", "'")


def _gitea(path: Path) -> Iterator[str]:
    messages: dict[str, list[str]] = {}
    for key, value in json.loads(path.read_text(encoding="utf-8")).items():
        if key.startswith("mail.") and isinstance(value, str):
            prefix = re.sub(r"\.(?:title|subject|text.*|body)$", "", key)
            messages.setdefault(prefix, []).append(value)
    yield from ("\n".join(parts) for parts in messages.values())


def _odoo(folder: Path) -> Iterator[tuple[str, str]]:
    """Subject and body of each mail template, with the example values its authors filled in."""
    import polib

    for path in sorted(folder.glob("addons/*/i18n/tr.po")):
        messages: dict[tuple[str, str], dict[str, str]] = {}
        for entry in polib.pofile(str(path)):
            for place, number in entry.occurrences:
                name = re.fullmatch(
                    r"model:mail\.template,(subject|body_html):(.+)", f"{place}:{number}".rstrip(":")
                )
                if name:
                    field, template = name.groups()
                    messages.setdefault(("en", template), {})[field] = entry.msgid
                    if entry.msgstr and not entry.fuzzy:
                        messages.setdefault(("tr", template), {})[field] = entry.msgstr
        for (language, _), parts in messages.items():
            if "body_html" in parts:
                yield language, clean(f"{parts.get('subject', '')}\n{parts['body_html']}")


def load_notices(folder: Path) -> Iterator[tuple[str, str, str]]:
    """Yield (product, language, text). Imports are local: only training needs these packages."""
    import polib
    import yaml

    for language in ("en", "tr"):
        locale = "tr_TR" if language == "tr" else "en"
        discourse = yaml.safe_load((folder / f"discourse.{language}.yml").read_text(encoding="utf-8"))
        found = [("discourse", text) for text in _discourse(discourse[locale])]
        found += [("keycloak", t) for t in _keycloak(folder / f"keycloak.{language}.properties")]
        mastodon = yaml.safe_load((folder / f"mastodon.{language}.yml").read_text(encoding="utf-8"))[language]
        devise = yaml.safe_load((folder / f"mastodon_devise.{language}.yml").read_text(encoding="utf-8"))
        for mailer in (
            mastodon["user_mailer"],
            mastodon["notification_mailer"],
            devise[language]["devise"]["mailer"],
        ):
            found += [("mastodon", text) for text in _mailer(mailer)]
        found += [("gitea", text) for text in _gitea(folder / f"gitea.{language}.json")]
        for path in sorted((folder / "prestashop" / "1.6" / language).rglob("*.txt")):
            found.append(("prestashop", path.read_text(encoding="utf-8", errors="replace")))
        for product, text in found:
            yield product, language, clean(text)

    for product, pattern in TEMPLATE_FILES.items():
        for path in sorted((folder / product).rglob(pattern)):
            yield product, "en", template_text(path.read_text(encoding="utf-8"))
    for language, text in _odoo(folder / "odoo"):
        yield "odoo", language, text
    for entry in polib.pofile(str(folder / "pretix.tr.po")):
        # Whole messages have several paragraphs; short entries are interface labels.
        if entry.msgid.count("\n") >= 2 and re.match(r"(?:Hello|Hi|Dear)\b", entry.msgid):
            yield "pretix", "en", clean(entry.msgid)
            if entry.msgstr and not entry.fuzzy:
                yield "pretix", "tr", clean(entry.msgstr)
