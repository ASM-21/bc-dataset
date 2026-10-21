# Changelog

All notable changes to this repo are listed here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).
Breaking changes to outputs or schemas happen only in major versions.

## [Unreleased]

### Added

- Shared tools in `tools/`: claims checker, console example runner, schema
  validator, data dictionary generator, canonical JSON writer, polite HTTP
  client, one-issue-per-failure GitHub issue tool, static site offline check,
  social preview renderer, keepalive and ship check.
- Makefile targets `verify`, `claims`, `examples`, `test`, `lint` and
  `ship-check`.
- CI and keepalive workflows with third-party actions pinned to commit SHAs.
- "Report a wrong value" issue form.
- Documentation skeletons, LICENSE, NOTICE, CITATION.cff, CONTRIBUTING.md and
  ROADMAP.md.
- A synthetic template demo that `make verify` runs through every tool.
