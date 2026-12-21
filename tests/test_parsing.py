from phishguard.parsing import html_to_text, parse_eml, parse_manual

EML = b"""From: =?utf-8?q?G=C3=BCvenlik?= <a@example.com>
Subject: =?utf-8?b?VmVyaWZ5IG5vdw==?=
MIME-Version: 1.0
Content-Type: multipart/alternative; boundary=x

--x
Content-Type: text/plain; charset=utf-8

Plain version with https://plain.example/a
--x
Content-Type: text/html; charset=utf-8

<p>Please verify your account today</p><div style="display:none">innocent words</div>
<a href="http://evil.example/a">www.bank.com</a>
--x--
"""


def test_parse_eml():
    email = parse_eml(EML)
    assert email.subject == "Verify now"
    assert email.header("From") == "Güvenlik <a@example.com>"
    assert "verify your account" in email.body
    assert "innocent" not in email.body
    assert {(x.url, x.text) for x in email.links} >= {
        ("http://evil.example/a", "www.bank.com"),
        ("https://plain.example/a", None),
    }


def test_malformed_input_does_not_raise():
    for raw in (
        b"",
        b"\xff\xfe\x00",
        b"Content-Type: text/html; charset=nope\n\n<p>hi",
        b"Subject: =?bad?q?=ZZ?=\n\nx",
        b"Content-Transfer-Encoding: base64\n\n@@@",
    ):
        parse_eml(raw)


def test_attachments_are_ignored():
    raw = b"Content-Type: text/plain\nContent-Disposition: attachment\n\nsecret"
    assert parse_eml(raw).body == ""


def test_manual_html_and_text():
    assert parse_manual(body='<a href="http://x.com/a">go</a>').links[0].text == "go"
    email = parse_manual("Hi", "see http://x.com/a", "me@x.com")
    assert email.links[0].url == "http://x.com/a"
    assert email.header("from") == "me@x.com"


def test_nested_hidden_elements():
    html = '<div style="display:none"><span style="display:none">a</span></div>b'
    assert html_to_text(html) == "b"


def test_raw_utf8_header():
    assert parse_eml("Subject: 1.000 € ödül\n\nx".encode()).subject == "1.000 € ödül"
