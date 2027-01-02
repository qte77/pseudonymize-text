### Fixed

- IBANs whose four-character groups are separated by a narrow no-break space,
  a thin space, a tab or a single line break are now detected, and get the same
  token as the unspaced form (#165)
