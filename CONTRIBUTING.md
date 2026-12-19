# Contributing

## Issue reports
- Include upstream commit SHA and exact provider file path.
- Include a minimal excerpt and line number.
- Explain security, privacy, or reliability impact.
- State whether behaviour was statically observed or runtime-verified.
- Include benign explanations or false-positive analysis where possible.

## Do not
- Publish tokens, API secrets, cookies, personal data, or private traffic captures.
- Claim a provider is malicious based only on obfuscation or a domain reference.
- Probe third-party endpoints or bypass authentication as part of this project.
- Submit unverified allegations.

## Pull requests
Keep scanners deterministic and dependency-free where practical. Add fixtures for new detection rules and document false-positive trade-offs. Never execute provider code in CI.
