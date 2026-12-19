# Nuvio Provider Security Audit

Independent, reproducible static security, privacy, and reliability review of providers in the [Nuvio All-in-One plugin](https://github.com/NuvioPlugin/All-in-One-Nuvio).

> **Current baseline:** 66 of 66 provider files were fetched and heuristically triaged at upstream commit `3f09a6ff4360498895e622877af7a32212f75038`. This is static triage, not a full behavioural audit or a malware verdict.

## Historical first-pass artifacts

These files preserve the original manual audit snapshot. The refreshed, automatically maintained reports under latest/ supersede them; notably, the cleaned hostname extractor now reports 116 literal hosts rather than the original 122.

- [Pinned provider inventory](data/provider-inventory.json) — manifest metadata and Git blob SHA for every provider file.
- [External hostname inventory](data/domain-inventory.json) — 122 distinct literal hostnames and the provider files that reference them.
- [Static scan summary](data/scan-summary.json) — heuristic pattern hits across the pinned snapshot.
- [Per-provider scan batches](data/scans/) — source sizes, blob SHAs, literal domains, and triage indicators.
- [Methodology](docs/methodology.md)
- [Threat model](docs/threat-model.md)
- [Initial manual observations](docs/findings/initial-observations.md)
- [Remote configuration supply-chain review](docs/findings/remote-config-dependencies.md)
- [External decryption service data-flow review](docs/findings/external-decryption-service.md)
- [Plugin settings credential-storage review](docs/findings/plugin-settings-are-not-a-secret-vault.md)
- [MovieBox and VidFast deep static review](docs/findings/moviebox-and-vidfast-deep-review.md)
- [Peachify and VixSrc deep static review](docs/findings/peachify-and-vixsrc-deep-review.md)
- [Static string-table triage tool](docs/static-string-table-tool.md)
- [Current official runtime architecture](docs/runtime-architecture.md)
- [Research source register](docs/research-sources.md)
- [Reddit community research snapshot](docs/reddit-community-research.md)
- [Operating the research workspace](docs/operations.md)

## Snapshot details

- Upstream repository: `NuvioPlugin/All-in-One-Nuvio`
- Branch: `main`
- Commit: `3f09a6ff4360498895e622877af7a32212f75038`
- Manifest blob: `6cd7241cdd8ef6b597e7704f2ee6de4657fc83a1`
- Manifest providers: 66; enabled: 66
- Source files fetched and scanned: 66
- Historical first-pass literal hostnames: 122; refreshed snapshot: 116
- Duplicate provider IDs/paths: none in this snapshot
- Manifest structural observations: NetMirror has no `formats` field; one language tag is not lowercase (`Ita`).
- Static string-table triage (19 Dec 2026): 51/66 provider files supported; 51 checksum-verified rotations; 57 decoded HTTP(S) hostnames. See [latest report](latest/string-table-summary.json).

## Live research workspace

- [Latest automated snapshot](latest/README.md)
- [Latest source commits and releases](latest/sources.json)
- [Provider/repository change summary](latest/change-summary.md)
- [Latest provider inventory](latest/provider-inventory.json)
- [Latest hostname inventory](latest/domain-inventory.json)
- [Latest static scan summary](latest/scan-summary.json)
- [Latest source findings](latest/source-scan-findings.json)
- [Latest static string-table triage](latest/string-table-summary.json)
- [Readable decoded-provider report](latest/string-table-summary.md)
- [Latest GitHub issue tracker](latest/github-issues.json)
- [Latest Reddit digest](latest/reddit/README.md)

The refresh workflow runs every 12 hours and can also be started manually from GitHub Actions. It tracks official Nuvio Mobile/TV source, the All-in-One provider repository, the community plugin directory and a community provider reference. Reddit feeds are best-effort because anonymous RSS/JSON access may be throttled.

## Run locally

Requires Python 3.10+; no third-party packages are required. The refresh script fetches the current configured GitHub sources itself.

```bash
python scripts/run_research.py
python scripts/validate_manifest.py PATH_TO_PROVIDER_REPOSITORY
python scripts/scan_providers.py PATH_TO_PROVIDER_REPOSITORY --json-out audit-results.json --markdown-out audit-results.md
python scripts/extract_domains.py PATH_TO_PROVIDER_REPOSITORY --out domains.json
python scripts/detect_obfuscation.py PATH_TO_PROVIDER_REPOSITORY --out obfuscation.json
python scripts/static_string_table.py PATH_TO_PROVIDER_REPOSITORY --out string-table-triage.json
python -m unittest discover -s tests -v
```

The string-table resolver models literal-bounded rotations and a constrained checksum-based obfuscator IIFE, using a restricted arithmetic evaluator and optional static Base64 decoding. It does not execute provider JavaScript; unsupported bootstrap shapes remain unresolved. See [tool limits](docs/static-string-table-tool.md).

The scripts read source as text only. They do not import, evaluate, or execute JavaScript, resolve DNS, or contact provider endpoints.

## Important interpretation

A flagged pattern is a **review lead**, not a vulnerability verdict. Some source strings contain examples of remote-page JavaScript (for example, an `eval(function...)` unpacker marker) or regex text that resembles an HTML sink. Those should not be counted as executable behaviour without manual context review. Crypto and Base64 references may be normal protocol implementation. Obfuscation is a reviewability concern, not proof of malicious intent.

## Scope limitations

- Static analysis only; no live playback, endpoint probing, traffic interception, or runtime instrumentation.
- Literal URL extraction misses constructed, encoded, relative, or remotely supplied destinations.
- Domain presence does not establish ownership, safety, or malicious intent.
- Provider source and remote configuration may change after the pinned snapshot.
- No provider is certified safe or malicious by this project.

## Responsible use

This repository is for defensive code review and transparency. Verify every claim against the exact source revision and preserve minimal evidence. Do not publish API keys, tokens, cookies, personal data, or private logs. See [CONTRIBUTING.md](CONTRIBUTING.md).
