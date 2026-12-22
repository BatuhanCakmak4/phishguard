"""Find every link in a message without opening any of them."""

from __future__ import annotations

import re
from html import unescape

from bs4 import BeautifulSoup

from ..config import MAX_TEXT_CHARS, MAX_URLS
from ..schemas import Link

# Schemes and www. are taken as they are; bare domains only with a path or a well-known TLD,
# so that "setup.py" or "e.g.this" is not mistaken for a link.
_URL = re.compile(
    r"""(?<![\w@.])(?:
        (?:https?|hxxps?|ftp)://[^\s<>"'\\^`{|}\u200b]+
      | www\.[^\s<>"'\\^`{|}]+
      | (?:[a-z0-9-]+\.)+(?:com|net|org|info|biz|top|xyz|online|site|shop|club|live|io|co|ru|cn|tr)
        (?:/[^\s<>"'\\^`{|}]*)?(?![\w@.-])
    )""",
    re.I | re.X,
)


def _clean(url: str) -> str:
    url = unescape(url).strip()
    url = re.sub(r"^hxxp", "http", url, flags=re.I).replace("[.]", ".")
    while url and url[-1] in ".,;:!?)]}*_'\"":
        if url[-1] == ")" and url.count("(") >= url.count(")"):
            break
        if url[-1] == "]" and "[" in url:
            break
        url = url[:-1]
    return url


def extract_urls_from_text(text: str) -> list[Link]:
    found: dict[str, Link] = {}
    for match in _URL.finditer(text[:MAX_TEXT_CHARS]):
        url = _clean(match.group(0))
        if len(url) > 4:
            found.setdefault(url, Link(url))
        if len(found) >= MAX_URLS:
            break
    return list(found.values())


def join_words(soup: BeautifulSoup) -> None:
    """Drop <wbr>. It only allows a line break, often inside a long address, and is not a space."""
    for tag in soup("wbr"):
        tag.unwrap()
    soup.smooth()


def extract_links_from_html(html: str) -> list[Link]:
    soup = BeautifulSoup(html[: MAX_TEXT_CHARS * 5], "html.parser")
    join_words(soup)
    links: list[Link] = []
    for tag in soup.find_all(["a", "area", "form"]):
        target = tag.get("href") or tag.get("action")
        if not target:
            continue
        # Browsers ignore whitespace inside href, attackers use it to break up patterns.
        url = re.sub(r"[\t\r\n]", "", str(target)).strip()
        if not url or url.startswith("#") or re.match(r"(?:mailto|tel|cid|sms|about):", url, re.I):
            continue
        text = " ".join(tag.get_text(" ").split()) if tag.name == "a" else None
        links.append(Link(url, text or None))
        if len(links) >= MAX_URLS:
            break
    return links
