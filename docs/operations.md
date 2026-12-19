# Operating the Nuvio research workspace

## One-command refresh

Requires Python 3.10+ and internet access to GitHub and Reddit public RSS.

    python scripts/run_research.py

The GitHub updater downloads the latest configured repository metadata, pins the All-in-One provider repository to a commit SHA, fetches its manifest and listed provider files as text, computes hashes, and regenerates:
- latest/sources.json
- latest/provider-inventory.json
- latest/domain-inventory.json
- latest/scan-summary.json
- latest/source-scan-findings.json
- latest/change-summary.md and latest/change-summary.json (provider, repository-commit and hostname deltas)

The Reddit collector writes:
- latest/reddit/Nuvio.json
- latest/reddit/nuvioaddons.json
- latest/reddit/index.json
- latest/reddit/README.md

The collector tries Reddit RSS/JSON and a search-index RSS fallback. Reddit may block or rate-limit anonymous access; this is recorded and does not invalidate the GitHub source snapshot. A separate manually curated Reddit research document preserves useful posts found during web research.

## GitHub Actions

Refresh Nuvio research runs every 12 hours, on relevant changes to main, or manually via Actions → Refresh Nuvio research → Run workflow. It commits changed latest/ data back to main.

The static CI workflow separately runs unit tests on code changes.

## Safety boundaries

- No provider source is executed by the refresh pipeline.
- No third-party streaming site, decoder endpoint, or provider API is contacted.
- No DNS, port, vulnerability, or availability probing is performed.
- GitHub and Reddit are treated as source metadata providers, not proof of safety.
- The pipeline records source commit IDs and hashes to make changes reviewable.
- If an upstream provider file is missing or cannot be fetched, the snapshot is marked incomplete and the workflow fails rather than silently presenting partial data as complete.

## Suggested workflow for a research session

1. Run the refresh workflow or python scripts/update_research.py.
2. Review latest/scan-summary.json for newly introduced signals.
3. Compare latest/provider-inventory.json with the previous Git commit.
4. Read changed provider files at the pinned upstream commit before writing findings.
5. Record each manual finding with exact source path, commit SHA, line range or code excerpt, data-flow description, impact, confidence and remediation.
6. Keep community reports in the Reddit digest with their original links and timestamps; do not present them as confirmed technical facts.
7. Run the static tests and, only where permitted, validate compatibility in an isolated Nuvio development environment.

## Local setup across machines

    git clone https://github.com/Reyatsu99/nuvio-provider-security-audit.git
    cd nuvio-provider-security-audit
    python scripts/run_research.py

The project has no third-party Python package dependencies. Git and Python 3.10+ are sufficient for local static research. On Windows, use py -3 scripts/run_research.py; on Linux/macOS, use python3 scripts/run_research.py. A Makefile is also provided for Linux/macOS.
