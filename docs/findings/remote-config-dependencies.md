# Remote configuration dependencies

**Snapshot:** upstream commit `3f09a6ff4360498895e622877af7a32212f75038`.

Static source review identified 14 providers that fetch a `domains.json` or `urls.json` file from a separate GitHub repository. The remote files are referenced through mutable branch paths rather than an immutable commit or content digest. If the provider trusts the returned domain values, a change to the remote JSON can redirect requests without changing the provider source.

| Providers | Remote configuration |
|---|---|
| 4KHDHub, FibWatch, HDHub4U, Movies4U, MoviesDrive, MoviesMod, UHDMovies | [phisher98/TVVVV domains.json](https://raw.githubusercontent.com/phisher98/TVVVV/refs/heads/main/domains.json) |
| Cineby, Goated, VidRock | [sapariyaneel/nuvio-plugin domains.json](https://raw.githubusercontent.com/sapariyaneel/nuvio-plugin/refs/heads/main/domains.json) |
| Movix, Nakios, Purstream | [wooodyhood/nuvio-repo domains.json](https://raw.githubusercontent.com/wooodyhood/nuvio-repo/main/domains.json) |
| ZinkMovies | [PirateZoro9/asura-providers urls.json](https://raw.githubusercontent.com/PirateZoro9/asura-providers/main/urls.json) |

The static scan also finds a GitHub URL in Anime-Sama that appears to identify the EventEmitter2 project; it is not counted as a remote domain configuration dependency.

## Risk and mitigations

This is a supply-chain trust boundary, not evidence that any repository or maintainer is malicious. Recommended controls:

1. Pin configuration to an immutable commit SHA, or publish and verify a signed/checksummed release.
2. Validate returned values against an allowlist of expected hostnames and URL schemes.
3. Reject unexpected redirects, credentials in URLs, and non-HTTPS destinations where HTTPS is supported.
4. Cache a last-known-good configuration and fail closed or degrade safely when validation fails.
5. Log the configuration revision and selected destination for reproducibility, without logging tokens or personal data.
6. Document the external dependency and its owner in provider metadata.

The audit did not execute these requests or test the remote repositories. Confirm the exact fetch and use sites in each provider before assigning a severity rating.
