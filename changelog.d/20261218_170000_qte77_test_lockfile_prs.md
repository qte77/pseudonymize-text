### Fixed

- `.github/workflows/python.yaml`: lint and tests also run on PRs that change only `uv.lock`, such as Dependabot's
  Python updates.
