### Fixed

- NER: entities labelled `PER` (the default model `xx_ent_wiki_sm`) are now
  reported as `name`; before, detected person names stayed in clear text (#163)
- IBANs written in groups separated by a single space or no-break space are now
  detected, and get the same token as the unspaced form (#163)

### Changed

- Docs: the output is no longer described as safe to share; review it and the
  report first, because detection is incomplete (#163)
- CI: a `ner` job installs the `[ner]` extra and the pinned model (#163)
