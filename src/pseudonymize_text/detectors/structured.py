"""Structured-ID detectors: email / phone / IBAN / credit-card / SSN.

All canonicalisation happens in-tree (``tokenize.canonicalize``) per
HASHING.md §8 — these detectors only validate that a candidate is real
(mod-97 / Luhn / phonenumbers.is_valid_number) and emit a ``Span`` over
the original surface text. The token derivation reads ``Span.text`` and
applies the per-type canonical form at hashing time.
"""

import re
from collections.abc import Iterator
from functools import cache

import phonenumbers
from stdnum import iban, numdb
from stdnum.luhn import is_valid as luhn_is_valid

from ..replacer import Span

_EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"
)
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
# Electronic form, or print form: 4-char groups split by exactly one separator
# character: space, tab, NBSP, thin space, narrow NBSP, or a line break (a wrap).
# One character each keeps the length arithmetic in _longest_valid_iban exact.
# The lookahead lets a candidate start inside an earlier, rejected one.
_IBAN_SEP = "[ \t\n\xa0\u2009\u202f]"
_IBAN_CANDIDATE_RE = re.compile(
    rf"\b(?=([A-Z]{{2}}\d{{2}}(?:[A-Z0-9]{{11,30}}"
    rf"|(?:{_IBAN_SEP}[A-Z0-9]{{4}}){{2,7}}(?:{_IBAN_SEP}[A-Z0-9]{{1,3}})?)\b))"
)
_IBAN_SEPARATOR_RE = re.compile(_IBAN_SEP)
_BBAN_PART_RE = re.compile(r"(\d+)![nac]")
_CC_CANDIDATE_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")


def detect_emails(text: str) -> Iterator[Span]:
    """Yield a ``Span`` for every RFC-ish email address."""
    for m in _EMAIL_RE.finditer(text):
        yield Span(
            start=m.start(),
            end=m.end(),
            text=m.group(0),
            type="email",
            detector="structured:email",
        )


def detect_phones(text: str, *, default_region: str | None = None) -> Iterator[Span]:
    """Yield a ``Span`` for every ``phonenumbers``-valid number in ``text``."""
    for match in phonenumbers.PhoneNumberMatcher(text, default_region):
        yield Span(
            start=match.start,
            end=match.end,
            text=match.raw_string,
            type="phone",
            detector="structured:phone",
        )


@cache
def _iban_length(country: str) -> int | None:
    """Length of the country's IBAN without separators, from the stdnum registry."""
    props = numdb.get("iban").info(country)[0][1]
    bban = props.get("bban")
    if not bban:
        return None
    return 4 + sum(int(n) for n in _BBAN_PART_RE.findall(bban))


def _longest_valid_iban(candidate: str) -> str | None:
    """Trim trailing groups to the country's IBAN length; a following word can look like one.

    Only that length can pass ``iban.is_valid``, so mod-97 runs at most once.
    """
    length = _iban_length(candidate[:2])
    if length is None:
        return None
    cuts = [m.start() for m in _IBAN_SEPARATOR_RE.finditer(candidate)]
    # The prefix ending at the k-th separator holds ``end - k`` IBAN characters.
    for k, end in enumerate([*cuts, len(candidate)]):
        if end - k == length:
            prefix = candidate[:end]
            return prefix if iban.is_valid(_IBAN_SEPARATOR_RE.sub("", prefix)) else None
    return None


def detect_ibans(text: str) -> Iterator[Span]:
    """Yield a ``Span`` for every mod-97-valid IBAN, unspaced or in print groups."""
    end = 0
    for m in _IBAN_CANDIDATE_RE.finditer(text):
        if m.start() < end:
            continue
        found = _longest_valid_iban(m.group(1))
        if found is None:
            continue
        end = m.start() + len(found)
        yield Span(
            start=m.start(),
            end=end,
            text=found,
            type="iban",
            detector="structured:iban",
        )


def detect_credit_cards(text: str) -> Iterator[Span]:
    """Yield a ``Span`` for every Luhn-valid credit-card-shaped number."""
    for m in _CC_CANDIDATE_RE.finditer(text):
        candidate = m.group(0)
        digits = re.sub(r"\D", "", candidate)
        if luhn_is_valid(digits):
            yield Span(
                start=m.start(),
                end=m.end(),
                text=candidate,
                type="cc",
                detector="structured:cc",
            )


def detect_ssns(text: str) -> Iterator[Span]:
    """Yield a ``Span`` for every US-format ``NNN-NN-NNNN`` SSN."""
    for m in _SSN_RE.finditer(text):
        yield Span(
            start=m.start(),
            end=m.end(),
            text=m.group(0),
            type="ssn",
            detector="structured:ssn",
        )
