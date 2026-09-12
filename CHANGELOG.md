# Changelog

All notable changes are documented here. The format follows Keep a Changelog;
the project uses semantic versioning after the initial alpha.

## [Unreleased]

### Fixed

- Prevent malformed JSON responses from poisoning the source cache and recover older invalid cached responses.
- Keep malformed or unsafe arXiv Atom responses within per-source degradation handling.
- Normalize official arXiv HTTP identifiers to HTTPS before source auditing.

## [0.2.0] - 2026-08-17

### Added

- Independent bounded HTTPS source snapshots with public-address and redirect
  checks, locator matching, content hashes, and explicit fixture handling.
- A deterministic 100-point golden evaluator plus five labelled offline
  positive and negative controls, exposed through `lhf eval`.
- `lhf audit` for evidence re-fetching and conservative claim-state rebuilding.
- A Codex plugin manifest and local MCP server for prompt preparation,
  finalization, validation, audit, evaluation, demo creation, and exact checks.

### Changed

- Live runs now perform parallel host-side source preflight and pass an
  explicitly untrusted candidate ledger into the research prompt.
- Strong verification states without an independent matching record are
  downgraded before reporting.

## [0.1.0] - 2026-08-17

### Added

- Repository and installable Codex Agent Skill with complete English and Chinese
  operating prompts and output contracts.
- Strict Pydantic research models and checked-in JSON Schemas.
- Transparent LHF Rank with separate discovery, verification, background,
  ambiguity, and competition axes.
- Structured Codex CLI bridge, capability detection, safe dry runs, timeout and
  redacted run logs.
- Official-API adapters for arXiv, OpenAlex, Crossref, Stack Exchange, and
  GitHub, with cache and graceful degradation.
- Exact integer verifier, negative control, whole-bundle schema verifier,
  Markdown/HTML reports, and a complete offline Demo.
- Idempotent manifest-owned Skill installation and conservative uninstall.
- Bilingual documentation, local quality gates, and keyless GitHub Actions CI.
