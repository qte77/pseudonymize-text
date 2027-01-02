### Fixed

- IBANs whose four-character groups are separated by a narrow no-break space,
  a thin space, a tab or one LF line break between two groups are now detected,
  and get the same token as the unspaced form (#165). CRLF line breaks are still
  missed.
