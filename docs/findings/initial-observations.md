# Initial observations

**Snapshot:** `NuvioPlugin/All-in-One-Nuvio` `main`, commit `3f09a6ff4360498895e622877af7a32212f75038`. Manifest blob: `6cd7241cdd8ef6b597e7704f2ee6de4657fc83a1`.

**Evidence status:** 66/66 provider files fetched and scanned as text. The automated pass is heuristic. Manual behavioural review is incomplete; no runtime or endpoint tests were performed.

## Repository-wide observations

- Manifest declares 66 providers; all 66 are enabled.
- Provider IDs and source paths are unique in this snapshot.
- All 66 provider source files were fetched and recorded by Git blob SHA.
- 122 distinct literal HTTP(S) hostnames were extracted. This is not a complete destination inventory: constructed strings, encoded URLs, relative paths, redirects, and remote configuration can add destinations.
- 51 files have generated identifier patterns and are compressed into one or two very long lines. This is a reviewability concern, not evidence of malicious behaviour.
- NetMirror is the only manifest entry without a `formats` field.
- The manifest contains a non-lowercase language tag, `Ita`; this is a consistency observation, not proof of runtime failure.

See [the pinned inventory](../../data/provider-inventory.json), [domain inventory](../../data/domain-inventory.json), [scan summary](../../data/scan-summary.json), and [per-file scan batches](../../data/scans/).

## Manual review leads

### Remote configuration and supply-chain boundary

The earlier manual review observed some providers obtaining domain/configuration values from separate GitHub repositories. A change to remote configuration may alter destinations without changing the provider file. Review pinning, integrity, validation, and host constraints before assigning severity.

### Embedded API credentials

TMDB API-key strings were observed in multiple providers. Validate key type, restrictions, and intended public use before describing them as exposed secrets. One earlier 4KHDHub review found a request path that appeared to log a full request URL containing the key.

### External decoding services

AnimeSalt and AnimeDekho referenced an external decoder service. Review what data is sent, whether identifiers or source URLs are included, response validation, and service failure behaviour.

### Provider-specific triage

- **MovieBox:** anonymous bearer-token use, request signing/crypto configuration, API host fallbacks, and Android-device/user-agent emulation were observed. These are protocol observations, not proof of tracking.
- **NetMirror:** a fallback path contains `Atomics.wait` and a synchronous busy-wait fallback. If reached on the runtime thread, it may block the host.
- **Peachify:** source accesses `localStorage` and contains substantial obfuscation. Trace the exact values read/written and whether they are transmitted before making a privacy claim.
- **DesiFlix:** a Promise.race timeout was observed; racing a promise does not itself abort the underlying network request.
- **Peachify / VixSrc:** very large bundled or obfuscated files require dependency separation and manual tracing.
- **VidSrc / VidLink:** external embed/API and resolver/decryption paths warrant destination validation and third-party data-flow review.

## False-positive controls

A first-pass pattern scan flagged `eval(function...)` markers in AnimeKai, AnimePahe, and Anime-Sama. Spot checks show these markers are used to locate/parse packed page scripts; they are not themselves proof of an executable `eval` call. A match for an `innerHTML =` pattern in HDHub4U also appears within a regex string used to parse scraped HTML, not necessarily a DOM sink. Treat scanner output as leads and inspect call sites.

## Next work

1. Re-run the improved scanner on a local checkout of the exact pinned commit and archive the complete output.
2. Deobfuscate provider-specific logic while separating vendored libraries.
3. Classify domains as provider origin, API, CDN, resolver, remote config, or unknown.
4. Trace data flow for storage, cookies, tokens, and external services.
5. Perform runtime testing only in an isolated environment with explicit scope.
