import socket

import pytest

from phishguard.schemas import Link
from phishguard.url.analyzer import analyze_link, analyze_urls, edit_distance, registered_domain
from phishguard.url.extractor import extract_links_from_html, extract_urls_from_text


def codes(url, text=None):
    return {f["code"] for f in analyze_link(Link(url, text))["findings"]}


def test_extracts_from_text():
    text = (
        "Go to https://a.com/x), www.b.org. or hxxp://c[.]net/p and evil.xyz/login, not setup.py or me@d.com"
    )
    assert [link.url for link in extract_urls_from_text(text)] == [
        "https://a.com/x",
        "www.b.org",
        "http://c.net/p",
        "evil.xyz/login",
    ]


def test_extracts_anchor_text_and_skips_mailto():
    html = '<a href="http://evil.com/a">www.paypal.com</a><a href="mailto:x@y.com">mail</a><a href="#x">t</a>'
    assert extract_links_from_html(html) == [Link("http://evil.com/a", "www.paypal.com")]


@pytest.mark.parametrize(
    ("url", "code"),
    [
        ("http://192.168.4.7/login", "ip_host"),
        ("http://0x7f000001/", "ip_host"),
        ("http://2130706433/", "ip_host"),
        ("https://bit.ly/abc", "shortener"),
        ("https://paypal.com@evil.com/", "userinfo"),
        ("https://a.b.c.d.example.com/", "many_subdomains"),
        ("https://paypa1.com/", "brand_lookalike"),
        ("https://microsfot.com/", "brand_lookalike"),
        ("https://xn--pypal-4ve.com/", "brand_lookalike"),
        ("https://paypal-security.com/", "brand_embedded"),
        ("https://paypal.com.evil.net/", "brand_subdomain"),
        ("https://example.com:8081/", "odd_port"),
        ("https://example.com/r?url=https://evil.com", "open_redirect"),
        ("https://example.com/" + "a" * 160, "very_long_url"),
        ("javascript:alert(1)", "dangerous_scheme"),
        ("http://[broken", "malformed_url"),
    ],
)
def test_suspicious_patterns(url, code):
    assert code in codes(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.paypal.com/signin",
        "https://amazon.nl/",
        "https://pineapple.com/",
        "https://tenant.onmicrosoft.com/",
        "https://github.com/a/b",
    ],
)
def test_legitimate_domains_are_not_brand_abuse(url):
    assert not {c for c in codes(url) if c.startswith("brand_")}


def test_https_does_not_lower_the_score():
    secure = analyze_link(Link("https://paypa1.com/"))
    assert "https_note" in {f["code"] for f in secure["findings"]}
    assert secure["score"] == 60


def test_visible_text_mismatch():
    assert "text_mismatch" in codes("https://evil.com/", "www.paypal.com")
    assert "text_mismatch" not in codes("https://mail.paypal.com/", "paypal.com")
    assert "text_mismatch" not in codes("https://evil.com/", "Click here")


def test_no_links_is_unavailable_not_safe():
    assert not analyze_urls([]).available


def test_riskiest_link_decides():
    result = analyze_urls([Link("https://github.com/"), Link("http://10.0.0.1/")])
    assert result.score == analyze_link(Link("http://10.0.0.1/"))["score"]


def test_analysis_never_uses_the_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("network access")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    analyze_link(Link("https://never-seen-before.example.co.uk/login"))


def test_helpers():
    assert registered_domain("a.b.example.co.uk") == "example.co.uk"
    assert edit_distance("paypal", "payapl") == 1


def test_real_sign_in_hosts_are_not_suspicious():
    assert analyze_link(Link("https://accounts.google.com/"))["score"] == 0
    assert analyze_link(Link("https://account-verify.onmicrosoft.com/"))["score"] > 0
