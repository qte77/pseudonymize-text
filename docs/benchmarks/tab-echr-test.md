# TAB echr_test: names and spaced IBANs

Results as recorded in [qte77/qte77#274](https://github.com/qte77/qte77/issues/274). Measured on 2026-12-31.

## What was measured

- Name mentions caught, and three valid spaced IBANs plus one invalid one.
- Dataset: the [Text Anonymization Benchmark](https://github.com/NorskRegnesentral/text-anonymization-benchmark), `echr_test.json`, 127 test cases. The data is not in this repo. The dataset commit used is not recorded in qte77/qte77#274.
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
- The measurement was done in a separate session and was not re-run for the record in qte77/qte77#274.
- The tool is still not safe on its own. Direct identifiers were hidden everywhere in their case for 42% of them (3% before). Dates and case numbers stay visible. None of the 127 cases came out free of direct identifiers. About half of the hidden text did not need hiding. Review the output before sharing it.

## Reproduce

No script for this run is recorded, here or in qte77/qte77#274. That issue gives the counting method, the model and the locked packages only.
