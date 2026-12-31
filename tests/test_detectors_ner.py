"""Tests for detectors/ner.py (issue #12).

The NER detector is gated behind the optional ``[ner]`` extra. Tests that
require ``spacy`` itself import-skip; tests that document the no-extra
fallback (clear ImportError with an install hint) run unconditionally.
"""

import sys
from types import SimpleNamespace

import pytest

from pseudonymize_text.detectors.ner import detect_ner


def test_detect_ner_raises_with_install_hint_when_spacy_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "spacy", None)
    with pytest.raises(ImportError, match=r"\[ner\]"):
        list(detect_ner("Alice met Bob in Paris"))


def test_detect_ner_maps_per_and_person_to_name(monkeypatch: pytest.MonkeyPatch) -> None:
    # Label schemes differ by model: xx_ent_wiki_sm says PER, others PERSON.
    text = "Angela Merkel met John Smith"
    ents = [
        SimpleNamespace(text="Angela Merkel", label_="PER", start_char=0, end_char=13),
        SimpleNamespace(text="John Smith", label_="PERSON", start_char=18, end_char=28),
    ]
    fake = SimpleNamespace(load=lambda _name: lambda _text: SimpleNamespace(ents=ents))
    monkeypatch.setitem(sys.modules, "spacy", fake)

    spans = list(detect_ner(text))

    assert [(s.text, s.type) for s in spans] == [
        ("Angela Merkel", "name"),
        ("John Smith", "name"),
    ]


def test_detect_ner_label_mapping() -> None:
    pytest.importorskip("spacy")
    try:
        import spacy

        spacy.load("xx_ent_wiki_sm")
    except (OSError, ImportError):
        pytest.skip("xx_ent_wiki_sm model not installed")

    text = "Yesterday John Smith met Angela Merkel at Siemens in Berlin."
    spans = list(detect_ner(text))

    assert {s.type for s in spans} == {"name", "org", "loc"}
    assert "Angela Merkel" in [s.text for s in spans if s.type == "name"]
    assert all(s.detector.startswith("ner:") for s in spans)


def test_detect_ner_stoplist_excludes() -> None:
    pytest.importorskip("spacy")
    try:
        import spacy

        spacy.load("xx_ent_wiki_sm")
    except (OSError, ImportError):
        pytest.skip("xx_ent_wiki_sm model not installed")

    text = "Alice met Bob in Paris."
    spans = list(detect_ner(text, stoplist=frozenset({"alice"})))
    assert all(s.text.lower() != "alice" for s in spans)
