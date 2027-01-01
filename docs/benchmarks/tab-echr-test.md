# TAB echr_test: names and spaced IBANs

Results as recorded in [qte77/qte77#274](https://github.com/qte77/qte77/issues/274). Measured on 2026-12-31. The name row was re-run on 2027-01-01 and gave the same counts; see [Reproduce](#reproduce).

## What was measured

- Name mentions caught, and three valid spaced IBANs plus one invalid one.
- Dataset: the [Text Anonymization Benchmark](https://github.com/NorskRegnesentral/text-anonymization-benchmark), `echr_test.json`, 127 test cases. The data is not in this repo. The dataset commit used is not recorded in qte77/qte77#274. The re-run used commit `558e09e`.
- Model: `xx_ent_wiki_sm` 3.7.0, the pinned model (see [ner-install.md](../ner-install.md)).
- Packages: as locked in `uv.lock`, which is the same at both commits (spaCy package 3.8.21).
- Before: commit `2488567`. After: commit `89ae464` ([#164](https://github.com/qte77/pseudonymize-text/pull/164)). `2488567` differs from the fix's parent only in a CI workflow and a changelog fragment.

A name mention counts as caught only if every letter and digit in it is hidden. Mentions from all annotators count. Mentions marked `NO_MASK` are left out.

## Results

| Measure | Before (`2488567`) | After (`89ae464`) | Bar |
| --- | --- | --- | --- |
| Name mentions caught | 460 of 4,138 (11%) | 3,539 of 4,138 (86%) | 70% |
| Valid spaced IBANs caught | 0 of 3 | 3 of 3 | 3 of 3 |
| Invalid spaced IBAN caught | no | no | no |

The name row counts mentions in the 127 court cases. The goal checks spaced IBANs with a test; see [IBAN tests](#iban-tests).

## IBAN tests

Both are in `tests/test_detectors_structured.py`:

- `tests/test_detectors_structured.py::test_detect_ibans_grouped_form_spans_exactly_the_iban`: valid grouped IBANs are caught. It has four cases: GB, DE and BE with spaces, and DE with no-break spaces. qte77/qte77#274 does not say which three cases its table counts.
- `tests/test_detectors_structured.py::test_detect_ibans_rejects_invalid_grouped_checksum`: a grouped IBAN with a wrong checksum is not caught.

## Limits

- The bar is not independent. It was set on 2026-12-30, after a trial of the fix had reached 74%. That trial used the newer model 3.8.0, which gives 7% before and 74% after.
- The measurement was done in a separate session. Only the name row was re-run (see [Reproduce](#reproduce)). The other figures on this page were not: the IBAN rows, the 3.8.0 trial and all figures in the next point.
- The tool is still not safe on its own. Direct identifiers were hidden everywhere in their case for 42% of them (3% before). Dates and case numbers stay visible. None of the 127 cases came out free of direct identifiers. About half of the hidden text did not need hiding. Review the output before sharing it.

## Reproduce

No script for the original run is recorded, here or in qte77/qte77#274. That issue gives the counting method, the model and the locked packages only.

The name row was re-run on 2027-01-01 with [`scripts/tab_echr_names.py`](../../scripts/tab_echr_names.py). It gives 460 of 4,138 at `2488567` and 3,539 of 4,138 at `89ae464`, the same as recorded. The script was written for the re-run, so two of its choices are reconstructions, not taken from the original run:

- Only mentions with entity type `PERSON` count.
- The tool runs the detection `pseudonymize apply --ner` does with the default detectors and types, with no term list and no ignore list.

Inputs of the re-run:

- Dataset commit `558e09e26d6b36f5f78440074e6a233946d98bd9`. `echr_test.json` has 127 cases and sha256 `cd0f0f15f84a8739654c7cf30c6be8ce27b051ef73974d39d792a0cb8c846379` (computed locally).
- Environment at each commit: Python 3.14, `uv sync --frozen --extra ner`, then the pinned model the way the `ner` job in `.github/workflows/python.yaml` installs it: `uv pip install --no-deps --require-hashes -r requirements-ner.txt`, with the wheel URL and hash from that job. The model asks for spaCy below 3.8, so without `--no-deps` the installer would replace the locked 3.8.21. CI tests Python 3.11 to 3.13; 3.14 is not tested there.
- Run from the root of this repo with each checkout's environment: `<checkout>/.venv/bin/python scripts/tab_echr_names.py <echr_test.json> <result.json>`. The two commits predate the script. It calls internal functions of the CLI and matches the code at both commits; it may need changes when they change.
