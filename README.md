# Nuvio Provider Security Audit

Independent, reproducible static security, privacy, and reliability review of providers in the [Nuvio All-in-One plugin](https://github.com/NuvioPlugin/All-in-One-Nuvio).

> **Status:** Initial project scaffold. Findings are preliminary static-analysis observations, not proof of malicious behaviour. No provider is executed by this project.

## Goals

- Inventory provider source files and their external dependencies.
- Flag potentially risky patterns for human review: dynamic code execution, storage/cookie access, embedded credentials, external decryption services, redirects, and blocking waits.
- Make review scope and evidence explicit, including what has **not** been audited.
- Run safe, deterministic static checks in CI without executing provider code or contacting provider endpoints.

## Current audit baseline

The earlier manual review covered the manifest and a readable subset of provider files, with deeper triage of Peachify, VixSrc, DesiFlix, MovieBox, VidSrc, and VidLink. Many other provider files are heavily compressed or obfuscated and remain unreviewed at the behavioural level.

See:
- [Methodology](docs/methodology.md)
- [Threat model](docs/threat-model.md)
- [Initial observations](docs/findings/initial-observations.md)
- [Provider inventory](data/provider-inventory.json)

The inventory is a starting point, not a claim that all providers have been audited.

## Run locally

Requires Python 3.10+; no third-party packages are required.

```bash
python scripts/scan_providers.py PATH_TO_PROVIDER_REPOSITORY --json-out audit-results.json --markdown-out audit-results.md
python scripts/extract_domains.py PATH_TO_PROVIDER_REPOSITORY --out domains.json
python scripts/detect_obfuscation.py PATH_TO_PROVIDER_REPOSITORY --out obfuscation.json
```

These tools read source as text only. They do not import, evaluate, or execute JavaScript.

## Severity and interpretation

A flagged pattern is a **review lead**, not a vulnerability verdict. Severity depends on context, reachability, data flow, user consent, and the provider runtime. Reports should include file path, line, evidence, impact, confidence, and remediation.

## Responsible use

This repository is for defensive code review and transparency. Do not use it to harass maintainers, bypass access controls, or make unsupported accusations. Verify findings against the exact source revision before publishing or reporting them upstream.

## Scope limitations

- Static analysis only unless a finding explicitly says otherwise.
- No live playback, endpoint probing, traffic interception, or runtime instrumentation is performed by the included scripts.
- Third-party APIs and domains may change independently of this repository.
- Do not commit API keys, tokens, personal data, copyrighted provider payloads, or private logs.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).