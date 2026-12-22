"""Turn raw .eml bytes or typed text into a ParsedEmail. Never touches the network."""

from __future__ import annotations

import re
import warnings
from email import message_from_bytes, policy
from email.header import decode_header
from email.message import Message

from bs4 import BeautifulSoup, MarkupResemblesLocatorWarning

from .config import MAX_TEXT_CHARS
from .schemas import Link, ParsedEmail
from .url.extractor import extract_links_from_html, extract_urls_from_text, join_words

warnings.filterwarnings("ignore", category=MarkupResemblesLocatorWarning)

_HTML_HINT = re.compile(r"<(?:html|body|a|div|p|br|table|span|img)\b[^>]*>", re.I)
_BLOCK_TAGS = ("br", "p", "div", "tr", "li", "h1", "h2", "h3", "h4", "table")
_HIDDEN_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?!\.?\d)", re.I)


def decode_header_value(value: object) -> str:
    """Decode RFC 2047 words, tolerating the broken charsets common in real mail."""
    # Raw 8-bit bytes arrive as surrogate escapes; turn them back into text first.
    text = _decode(str(value).encode("utf-8", "surrogateescape"), None)
    parts: list[str] = []
    try:
        chunks = decode_header(text)
    except Exception:  # malformed encoded word
        return " ".join(text.split())
    for chunk, charset in chunks:
        if isinstance(chunk, bytes):
            parts.append(_decode(chunk, charset))
        else:
            parts.append(chunk)
    return " ".join("".join(parts).split())


def _decode(data: bytes, charset: str | None) -> str:
    for candidate in (charset, "utf-8"):
        if not candidate:
            continue
        try:
            return data.decode(candidate)
        except (LookupError, UnicodeDecodeError, ValueError):
            continue
    return data.decode("latin-1", "replace")


def html_to_text(html: str) -> str:
    """Visible text of an HTML body. Hidden elements are dropped: they are a common
    way to poison text classifiers with harmless words the reader never sees."""
    soup = BeautifulSoup(html[: MAX_TEXT_CHARS * 5], "html.parser")
    for tag in soup(["script", "style", "head", "title", "noscript", "template"]):
        tag.decompose()
    for tag in soup.find_all(style=_HIDDEN_STYLE):
        if not tag.decomposed:
            tag.decompose()
    join_words(soup)
    for tag in soup.find_all(_BLOCK_TAGS):
        tag.append("\n")
    text = soup.get_text(" ")
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def _part_text(part: Message) -> str:
    payload = part.get_payload(decode=True)
    if not isinstance(payload, bytes):
        raw = part.get_payload()
        return raw if isinstance(raw, str) else ""
    return _decode(payload, part.get_content_charset())


def _merge_links(*groups: list[Link]) -> list[Link]:
    merged: dict[tuple[str, str | None], Link] = {}
    seen_urls: set[str] = set()
    for group in groups:
        for link in group:
            if link.text is None and link.url in seen_urls:
                continue
            seen_urls.add(link.url)
            merged.setdefault((link.url, link.text), link)
    labelled = {link.url for link in merged.values() if link.text}
    return [x for x in merged.values() if x.text or x.url not in labelled]


def parse_eml(raw: bytes) -> ParsedEmail:
    # compat32 is used on purpose: the modern policy raises on many malformed real messages.
    message = message_from_bytes(raw, policy=policy.compat32)
    plain: list[str] = []
    html: list[str] = []
    for part in message.walk():
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        kind = part.get_content_type()
        if kind == "text/plain":
            plain.append(_part_text(part))
        elif kind == "text/html":
            html.append(_part_text(part))

    headers: dict[str, list[str]] = {}
    for name, value in message.raw_items():
        headers.setdefault(name.lower(), []).append(decode_header_value(value))

    plain_text = "\n".join(plain).strip()
    # Some senders label HTML as text/plain.
    if plain_text and not html and _HTML_HINT.search(plain_text):
        html, plain_text = [plain_text], ""
    html_source = "\n".join(html)
    html_text = html_to_text(html_source) if html_source else ""
    # Mail clients show the HTML part when there is one, so that is what we analyse.
    body = (html_text if len(html_text) >= 20 else plain_text or html_text)[:MAX_TEXT_CHARS]
    links = _merge_links(
        extract_links_from_html(html_source) if html_source else [],
        extract_urls_from_text(html_text),
        extract_urls_from_text(plain_text),
    )
    subject = (headers.get("subject") or [""])[0]
    return ParsedEmail(subject=subject, body=body, links=links, headers=headers)


def parse_manual(subject: str = "", body: str = "", sender: str = "", reply_to: str = "") -> ParsedEmail:
    """Build an e-mail from typed fields. The body may be plain text or pasted HTML."""
    body = body[:MAX_TEXT_CHARS]
    headers: dict[str, list[str]] = {}
    for name, value in (("subject", subject), ("from", sender), ("reply-to", reply_to)):
        if value.strip():
            headers[name] = [value.strip()]
    if _HTML_HINT.search(body):
        text = html_to_text(body)
        links = _merge_links(extract_links_from_html(body), extract_urls_from_text(text))
    else:
        text, links = body.strip(), extract_urls_from_text(body)
    return ParsedEmail(subject=subject.strip(), body=text, links=links, headers=headers)
