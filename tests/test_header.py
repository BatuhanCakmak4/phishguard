from phishguard.header.analyzer import analyze_headers
from phishguard.schemas import ParsedEmail


def run(**headers):
    return analyze_headers(ParsedEmail(headers={k.replace("_", "-"): [v] for k, v in headers.items()}))


def codes(result):
    return {f.code for f in result.findings}


def test_missing_information_is_not_evidence():
    result = run(**{"from": "Ann <ann@example.com>"})
    assert result.available and result.score == 0
    assert "auth_unverified" in codes(result)


def test_no_headers_is_unavailable():
    assert not run().available


def test_none_and_temperror_do_not_score():
    result = run(
        **{"from": "a@example.com", "authentication_results": "mx; spf=none; dkim=temperror; dmarc=none"}
    )
    assert result.score == 0


def test_mismatches():
    result = run(**{"from": "Bank <info@bank.com>", "reply_to": "x@gmail.com", "return_path": "<b@evil.net>"})
    assert {"reply_to_mismatch", "return_path_mismatch"} <= codes(result)


def test_same_organisation_subdomain_is_not_a_mismatch():
    result = run(**{"from": "a@example.com", "return_path": "<bounce@mail.example.com>"})
    assert result.score == 0


def test_authentication_failures():
    result = run(**{"from": "a@example.com", "authentication_results": "mx; spf=fail; dkim=fail; dmarc=fail"})
    assert {"spf_fail", "dkim_fail", "dmarc_fail"} <= codes(result)
    assert result.score > 60


def test_only_the_topmost_result_is_trusted():
    email = ParsedEmail(
        headers={
            "from": ["a@example.com"],
            "authentication-results": [
                "mx.receiver; spf=fail",
                "forged.sender; spf=pass; dkim=pass; dmarc=pass",
            ],
        }
    )
    result = analyze_headers(email)
    assert result.details["spf"] == "fail"
    assert result.details["dmarc"] == "unknown"


def test_display_name_impersonation():
    assert "display_name_brand" in codes(run(**{"from": "PayPal Support <help@random-host.net>"}))
    assert "display_name_brand" not in codes(run(**{"from": "PayPal <service@paypal.com>"}))
