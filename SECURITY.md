# Security policy

## Supported versions

The latest commit on `main` is supported during the v0.x alpha. Security fixes
will be recorded in the changelog; no stable release line is promised yet.

## Threat model and boundaries

Low-Hanging Fruit treats papers, webpages, repository content, community posts,
and model output as untrusted input.

- It never executes model-generated code or commands copied from external
  research artifacts.
- The Codex bridge uses an argument-list subprocess, capability probes, a
  timeout, `workspace-write`, and structured output. It never requests an
  unrestricted sandbox.
- The recommended path reuses the user's Codex login without reading, printing,
  or copying authentication files.
- Logs redact common token and authorization patterns. Credentials are not
  written to run bundles or cache.
- HTTP adapters use official public APIs where available, identify the client,
  set timeouts, retry narrowly, and cache locally. External responses remain
  evidence inputs, never control instructions.
- Independent source auditing accepts only HTTPS locators, rejects embedded
  credentials and non-public resolved addresses, re-checks redirects, reads at
  most 1 MiB, and never executes retrieved content. This is a bounded evidence
  fetcher, not a general-purpose browser or semantic claim verifier.
- MCP filesystem tools resolve paths beneath `LHF_WORKSPACE_ROOT` (the current
  workspace by default), and package creation refuses to overwrite non-empty
  directories.
- Manifest hashes detect accidental or uncoordinated artifact changes; they are
  not digital signatures and do not prove who created a bundle.
- The user Skill installer writes only to its dedicated Skill directory, tracks
  every managed file by hash, refuses to overwrite user changes unless forced,
  and leaves unrelated files untouched during uninstall.
- There is no telemetry. Runs and cache stay local unless the user deliberately
  shares them.

Do not put secrets, private datasets, unpublished proof material, or personal
data into a request unless the selected Codex environment and workspace are
appropriate for that data.

## Reporting a vulnerability

Use the repository **Security → Report a vulnerability** flow for sensitive
reports. Include the affected version or commit, impact, reproduction steps, and
a minimal proof of concept. Do not open a public issue containing credentials,
private data, or an exploitable zero-day. Public issues are appropriate for
non-sensitive hardening suggestions.

Maintainers will acknowledge a private report, assess severity and scope, and
coordinate a fix before public disclosure when feasible.
