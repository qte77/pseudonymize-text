"""Count TAB echr_test name mentions that pseudonymize-text fully hides.

Usage (from a checkout with the ner extra and the pinned model installed):

    uv run python scripts/tab_echr_names.py <echr_test.json> <result.json>

Counting rules, see docs/benchmarks/tab-echr-test.md:

- Mentions: every annotator's entity_mentions with entity_type PERSON and
  identifier_type other than NO_MASK. A mention tagged by several annotators
  counts once per annotator.
- Caught: every letter and digit of the mention lies inside a replaced span.
- Tool run: the detection `pseudonymize apply --ner` does with its default
  detectors and types, no term list and no ignore list, on the whole text.
  Replaced text becomes a same-length run of NUL characters, so offsets in the
  output match offsets in the input.

The script calls internal functions of the CLI, so it may need changes when
those change.
"""

import json
import sys
from importlib import metadata
from pathlib import Path

from pseudonymize_text import cli
from pseudonymize_text.replacer import apply_spans

MARK = "\0"


def default_types():
    args = cli._build_parser().parse_args(["apply", "in", "out"])
    return {t.strip() for t in args.types.split(",") if t.strip()}


def hidden_text(text, types):
    detectors = {"literal", "structured", "ner"}
    spans = cli._detect_spans_for_text(text, [], detectors, types)
    out = apply_spans(text, spans, lambda s: MARK * (s.end - s.start))
    if len(out) != len(text):
        raise RuntimeError("replacement changed the text length")
    return out


def name_mentions(doc):
    for annotator, ann in doc["annotations"].items():
        for m in ann["entity_mentions"]:
            if m["entity_type"] == "PERSON" and m["identifier_type"] != "NO_MASK":
                yield annotator, m


def count(docs, types):
    total = caught = offset_mismatch = no_alnum = 0
    per_annotator = {}
    for doc in docs:
        text = doc["text"]
        out = hidden_text(text, types)
        for annotator, m in name_mentions(doc):
            start, end = m["start_offset"], m["end_offset"]
            offset_mismatch += text[start:end] != m["span_text"]
            idx = [i for i in range(start, end) if text[i].isalnum()]
            no_alnum += not idx
            ok = all(out[i] == MARK for i in idx)
            total += 1
            caught += ok
            row = per_annotator.setdefault(annotator, [0, 0])
            row[0] += 1
            row[1] += ok
    return {
        "documents": len(docs),
        "mentions": total,
        "caught": caught,
        "share": round(caught / total, 4) if total else None,
        "offset_mismatch": offset_mismatch,
        "mentions_without_alnum": no_alnum,
        "per_annotator": per_annotator,
    }


def main(data_path, out_path):
    docs = json.loads(Path(data_path).read_text(encoding="utf-8"))
    types = default_types()
    result = count(docs, types)
    result["types"] = sorted(types)
    result["spacy"] = metadata.version("spacy")
    result["model"] = metadata.version("xx_ent_wiki_sm")
    Path(out_path).write_text(json.dumps(result, indent=1), encoding="utf-8")
    summary = {k: v for k, v in result.items() if k not in ("per_annotator", "types")}
    print(json.dumps(summary))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
