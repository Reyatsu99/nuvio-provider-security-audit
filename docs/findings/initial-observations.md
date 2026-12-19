# Initial observations

**Snapshot:** \`NuvioPlugin/All-in-One-Nuvio\` \`main\`, commit \`3f09a6ff4360498895e622877af7a32212f75038\`. Manifest blob: \`6cd7241cdd8ef6b597e7704f2ee6de4657fc83a1\`.

**Evidence status:** 66/66 provider files fetched and scanned as text. The automated pass is heuristic. Manual behavioural review is incomplete; no runtime or endpoint tests were performed.

## Repository-wide observations

- Manifest declares 66 providers; all 66 are enabled.
- Provider IDs and source paths are unique in this snapshot.
- All 66 provider source files were fetched and recorded by Git blob SHA.
- 122 distinct literal HTTP(S) hostnames were extracted. This is not a complete destination inventory: constructed strings, encoded URLs, relative paths, redirects, and remote configuration can add destinations.
- 51 files have generated identifier patterns and are compressed into one or two very long lines. This is a reviewability concern, not evidence of malicious behaviour.
- NetMirror is the only manifest entry without a \`formats\` field.
- The manifest contains a non-lowercase language tag, \`Ita\`; this is a consistency observation, not proof of runtime failure.

See [the pinned inventory](../../data/provider-inventory.json), [domain inventory](../../data/domain-inventory.json), [scan summary](../../data/scan-summary.json), and [per-file scan batches](../../data/scans/).

## Manual review leads

### Remote configuration and supply-chain boundary

Fourteen providers reference mutable branch-based JSON configuration in other GitHub repositories: 4KHDHub, FibWatch, HDHub4U, Movies4U, MoviesDrive, MoviesMod, UHDMovies, Cineby, Goated, VidRock, Movix, Nakios, Purstream, and ZinkMovies. A GitHub URL in Anime-Sama appears to identify the EventEmitter2 project and is not counted as a remote domain-config feed. See the [dedicated dependency review](remote-config-dependencies.md).

This is a supply-chain boundary, not evidence that the repositories are malicious. Pinning and validating configuration is the key remediation.

### External decryption service

VidFast declares an obfuscated \`DECRYPT_API\` constant. Its source fetches page text, then sends that text in a JSON POST body to \`DECRYPT_API\` for processing. This is a concrete third-party data-flow lead. The destination hostname is encoded in the provider's string table and has not yet been resolved; do not infer the operator or trustworthiness from the variable name alone. Review the exact request construction in [the pinned VidFast source](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/vidfast.js).

The first-pass decoder heuristic also matched 1Shows because the file contains ordinary \`decodeURIComponent\` and a URL on the same minified line. That match was removed as a false positive in scan version 3.

### Embedded API credentials

TMDB API-key strings were observed in multiple providers. Validate key type, restrictions, and intended public use before describing them as exposed secrets. One earlier 4KHDHub review found a request path that appeared to log a full request URL containing the key.

### Provider-specific reliability and privacy leads

- **NetMirror:** a fallback path contains \`Atomics.wait\` and a synchronous busy-wait fallback. If reached on the runtime thread, it may block the host. See [pinned source](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/netmirror.js).
- **Peachify:** source accesses \`localStorage\` and contains substantial obfuscation. Trace the exact values read/written and whether they are transmitted before making a privacy claim. See [pinned source](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/peachify.js).
- **DesiFlix:** a Promise.race timeout was observed; racing a promise does not itself abort the underlying network request.
- **MovieBox:** anonymous bearer-token use, request signing/crypto configuration, API host fallbacks, and Android-device/user-agent emulation were observed. These are protocol observations, not proof of tracking.
- **Anime-Sama:** the only Function-constructor match is \`Function("return this")()\` in bundled utility code for global-object detection. It does not appear to evaluate provider-controlled input, but should be kept as a review lead until the bundled dependency is attributed.
- **HDHub4U:** the scanner matches an \`innerHTML =\` expression inside a regex string used to parse scraped HTML, not an assignment to the provider runtime DOM.

## Heuristic scan v3

The refined scan records:
- 15 GitHub URL references across 15 providers; 14 are remote JSON domain/URL feeds, one is a library/project reference.
- 1 external decryption API variable reference (VidFast).
- 1 \`Atomics.wait\` reference (NetMirror).
- 1 \`localStorage\` reference (Peachify).
- 51 files with generated identifiers and one/two-line compression.
- 11 crypto references and 15 Base64 decoding references; both can be normal implementation details.

The scanner is regex-based, not AST-based. Every result requires manual source tracing. See [scan summary](../../data/scan-summary.json).

## Next work

1. Deobfuscate VidFast's string table sufficiently to identify the decryption service hostname and document the precise data sent.
2. Trace the 14 remote JSON configuration call sites and validate returned values/redirects.
3. Attribute large bundled libraries in Peachify and VixSrc, separating library code from provider logic.
4. Trace storage and token data flow to determine whether any user-derived information is transmitted.
5. Perform runtime testing only in an isolated environment with explicit scope.
