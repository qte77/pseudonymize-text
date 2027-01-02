"""Tests for detectors/structured.py (issue #11)."""

import pytest

from pseudonymize_text.detectors.structured import (
    detect_credit_cards,
    detect_emails,
    detect_ibans,
    detect_phones,
    detect_ssns,
)
from pseudonymize_text.tokenize import canonicalize, hmac_token


def test_detect_emails_basic() -> None:
    text = "contact alice@example.com or bob.smith+tag@sub.acme.co.uk today"
    spans = list(detect_emails(text))

    assert [s.text for s in spans] == [
        "alice@example.com",
        "bob.smith+tag@sub.acme.co.uk",
    ]
    assert all(s.type == "email" for s in spans)
    assert all(s.detector == "structured:email" for s in spans)


def test_detect_emails_ignores_lookalikes() -> None:
    text = "no@ here, @starts, dangling@, plain.user"
    assert list(detect_emails(text)) == []


def test_detect_phones_e164_acceptable() -> None:
    pytest.importorskip("phonenumbers")
    text = "Call +49 30 12345678 or 030 12345678 (DE) tomorrow"
    spans = list(detect_phones(text, default_region="DE"))
    assert any("12345678" in s.text for s in spans)
    assert all(s.detector == "structured:phone" for s in spans)


def test_detect_ibans_validates_mod97() -> None:
    pytest.importorskip("stdnum")
    text = "Wire to DE89370400440532013000 (valid) or DE89370400440532013001 (invalid)"
    spans = list(detect_ibans(text))
    assert [s.text for s in spans] == ["DE89370400440532013000"]
    assert all(s.detector == "structured:iban" for s in spans)


def test_detect_credit_cards_luhn_validated() -> None:
    pytest.importorskip("stdnum")
    text = "Card 4111-1111-1111-1111 (valid Luhn), bogus 4111-1111-1111-1112"
    spans = list(detect_credit_cards(text))
    assert [s.text for s in spans] == ["4111-1111-1111-1111"]
    assert all(s.detector == "structured:cc" for s in spans)


def test_detect_ssns_us_format() -> None:
    text = "SSN 123-45-6789 reported; bad: 12-34-5678 or 1234567890"
    spans = list(detect_ssns(text))
    assert [s.text for s in spans] == ["123-45-6789"]
    assert all(s.detector == "structured:ssn" for s in spans)


@pytest.mark.parametrize(
    ("spaced", "tail"),
    [
        ("GB29 NWBK 6016 1331 9268 19", " UK account"),
        ("DE89 3704 0044 0532 0130 00", " EUR"),
        ("DE89\u00a03704\u00a00044\u00a00532\u00a00130\u00a000", " EUR"),
        # Last group is a full four characters, so the next word looks like a group.
        ("BE71 0961 2345 6769", " BANK"),
    ],
)
def test_detect_ibans_grouped_form_spans_exactly_the_iban(spaced: str, tail: str) -> None:
    spans = list(detect_ibans(f"IBAN {spaced}{tail}"))

    assert [(s.start, s.text) for s in spans] == [(5, spaced)]


def test_detect_ibans_grouped_form_gets_same_token_as_unspaced() -> None:
    text = "GB29 NWBK 6016 1331 9268 19 and GB29NWBK60161331926819"
    tokens = [
        hmac_token(b"k" * 32, "IBAN", "v", canonicalize(s.text, s.type))
        for s in detect_ibans(text)
    ]

    assert len(tokens) == 2
    assert tokens[0] == tokens[1]


@pytest.mark.parametrize(
    "sep",
    [
        pytest.param("\u202f", id="narrow-no-break-space"),
        pytest.param("\u2009", id="thin-space"),
        pytest.param("\t", id="tab"),
    ],
)
def test_detect_ibans_other_group_separators(sep: str) -> None:
    spaced = sep.join(["DE89", "3704", "0044", "0532", "0130", "00"])
    spans = list(detect_ibans(f"IBAN {spaced} EUR"))

    assert [(s.start, s.text) for s in spans] == [(5, spaced)]
    assert canonicalize(spans[0].text, spans[0].type) == "DE89370400440532013000"


def test_detect_ibans_wrapped_over_one_line_break() -> None:
    spans = list(detect_ibans("IBAN DE89 3704 0044\n0532 0130 00 EUR"))

    assert [s.text for s in spans] == ["DE89 3704 0044\n0532 0130 00"]
    assert canonicalize(spans[0].text, spans[0].type) == "DE89370400440532013000"


def test_detect_ibans_wrap_stops_at_country_length() -> None:
    # A four-letter word on the next line looks like one more group.
    spans = list(detect_ibans("BE71 0961 2345\n6769\nBANK"))

    assert [s.text for s in spans] == ["BE71 0961 2345\n6769"]


def test_detect_ibans_not_joined_across_blank_line() -> None:
    assert list(detect_ibans("DE89 3704 0044\n\n0532 0130 00")) == []


def test_detect_ibans_found_after_iban_shaped_reference() -> None:
    # "XY12" looks like the start of an IBAN and must not consume the real one.
    spans = list(detect_ibans("Ref XY12 DE89 3704 0044 0532 0130 00"))

    assert [s.text for s in spans] == ["DE89 3704 0044 0532 0130 00"]


def test_detect_ibans_rejects_invalid_grouped_checksum() -> None:
    assert list(detect_ibans("GB29 NWBK 6016 1331 9268 18 UK")) == []


def test_detect_ibans_checks_each_candidate_at_most_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Dense IBAN-shaped text costs one mod-97 check per candidate, not one per group.

    Only the trim with the country's IBAN length can be valid, so the others are
    skipped before validating (#164 review).
    """
    from pseudonymize_text.detectors import structured

    calls = 0
    real_is_valid = structured.iban.is_valid

    def counting_is_valid(number: str, check_country: bool = True) -> bool:
        nonlocal calls
        calls += 1
        return real_is_valid(number, check_country=check_country)

    monkeypatch.setattr(structured.iban, "is_valid", counting_is_valid)
    # 50 candidates of 7 groups; a German IBAN has 22 characters, which no trim here has.
    dense = "\n".join("DE00 AAAA BBBB CCCC DDDD EEEE FFFF GGGG" for _ in range(50))
    # 50 candidates with 22 characters but a bad checksum: one check each.
    sized = "\n".join("DE00 AAAA BBBB CCCC DDDD EE" for _ in range(50))

    assert list(detect_ibans(dense)) == []
    assert list(detect_ibans(sized)) == []
    assert calls <= 50
