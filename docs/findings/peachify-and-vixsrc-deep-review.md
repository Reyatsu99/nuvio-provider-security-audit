# Deep review: Peachify and VixSrc (static triage)

**Review basis:** `NuvioPlugin/All-in-One-Nuvio` at commit `3f09a6ff4360498895e622877af7a32212f75038`. Source-only analysis; neither provider was executed and no endpoint was contacted.

## Executive summary

| Provider | Source size | Observed structure | Current disposition |
|---|---:|---|---|
| Peachify | ~720.7 KB | Strongly obfuscated string-array bundle; localStorage compatibility shim; browser/runtime capability checks; fetch wrapper with AbortSignal timeout; two literal Peachify hosts | Not fully audited; prioritize string-table recovery and data-flow tracing |
| VixSrc | ~1.08 MB | Strongly obfuscated bundle containing large fetch/Request/Response/XMLHttpRequest/WebSocket compatibility implementations, abort handling and stream formatting | Not fully audited; separate bundled platform libraries from provider-specific logic |

## Peachify

Source: [providers/peachify.js at audited commit](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/peachify.js)

Confirmed literal hosts:
- `uwu.eat-peach.sbs`
- `usa.eat-peach.sbs`

Source observations:
1. The file is a 720 KB obfuscated bundle with a large encoded string table and indexed string decoder. The bootstrap rotates the string array to align an arithmetic checksum; this is a common obfuscator pattern and not, by itself, evidence of malicious behavior.
2. The bundle contains a compatibility layer that attempts to use `localStorage` for a web-storage path and includes a storage abstraction with methods such as `setItem` and `clearItems`. The presence of a compatibility shim does not establish what values the provider persists. The exact keys and data need decoder-assisted tracing.
3. It checks browser/runtime capabilities including `navigator.hardwareConcurrency` and Worker/Blob support. In the observed context, this is consistent with environment capability detection; it does not prove collection or transmission of a hardware fingerprint.
4. A fetch wrapper uses `AbortSignal.timeout` when available and logs a shortened URL when a timeout occurs. This is a reliability feature, but URL query parameters can contain tokens, so logging should be checked after decoding the call sites.
5. Several `Function(` text occurrences exist in the bundle. Because the source is heavily obfuscated and may include compatibility/runtime code, this pass cannot distinguish all occurrences between active provider logic, bundled dependencies, and string content. Do not interpret the raw match as proof that remote code is evaluated.

### Peachify decoded string-table results

The static-only resolver successfully recovered the 1,356-entry table, verified rotation count **276** against the bootstrap checksum, and resolved 179 decoder call sites. Decoded call-site strings contain `https://usa.eat-peach.sbs`, `https://uwu.eat-peach.sbs`, and TMDB API URLs. These are statically recovered strings, not proof that every destination is reached in every execution path. The resolver did not execute the provider or contact these hosts.

## VixSrc

Source: [providers/vixsrc.js at audited commit](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/vixsrc.js)

Confirmed literal base URL:
- `https://komiknostalgia.id`

Source observations:
1. The file is approximately 1.08 MB and begins with an obfuscated string-table rotation routine. It includes a large amount of bundled network/runtime compatibility code.
2. The bundle contains implementations and references for Fetch, Request/Response, XMLHttpRequest, WebSocket, AbortController and related web-platform interfaces. Their presence may reflect bundled polyfills/dependencies. It does not establish that the provider itself opens WebSocket connections or uses every API.
3. The provider-specific section exposes a `getVixSrcBaseUrl()` function returning `https://komiknostalgia.id`, obtains a stream formatter and quality helper, and defines a TMDB API key constant behind the obfuscated decoder.
4. It reads an optional `VIXSRC_PROXY` environment variable and attempts to load `ProxyAgent` from `undici`. This appears to support proxy configuration in compatible runtimes; actual use and the resolved proxy path need follow-up tracing.
5. Because the URL strings and many identifiers are encoded, the literal-host scan is incomplete by design. No claim is made that `komiknostalgia.id` is the only network destination.

### VixSrc decoded string-table results

The static-only resolver recovered the 1,862-entry table, verified rotation count **465**, and resolved 884 decoder call sites. The decoded URL call-site inventory contains `api.themoviedb.org`; the separately observed literal provider base URL remains `komiknostalgia.id`. The decoded-host result is not a complete network inventory: constructed, concatenated, relative, or remotely supplied destinations can be missed.

## Risk interpretation

- **Reviewability:** both files are difficult to audit because meaningful names and strings are hidden. Their size and obfuscation increase the cost of verifying behavior.
- **Privacy:** Peachify's storage and environment-capability code deserves a targeted trace to determine which values are persisted and whether they leave the device.
- **Network trust:** both providers contact third-party infrastructure. The exact full destination set and request payloads remain unresolved.
- **No malware verdict:** no source-level evidence in this pass proves credential theft, malicious persistence, or device fingerprint exfiltration.

## Next steps

- [x] Implement a static-only string-table resolver with checksum-verified rotation and call-site host extraction.
- [ ] For Peachify, trace storage keys/values, fetch call sites, timeout logging, and any values derived from navigator/device capabilities.
- [ ] For VixSrc, distinguish provider-owned code from bundled polyfills, enumerate provider-specific fetch destinations, and trace proxy configuration.
- [x] Re-run decoded host extraction and publish the machine-readable results in `latest/string-table-summary.json`.
- [ ] Keep both providers marked not fully audited until these traces are complete.

## Method limitations

No JavaScript was executed or imported. No endpoint was probed, no DNS lookup was performed, and no live traffic was captured. Static token matches can occur inside bundled libraries or encoded data and must be interpreted in context. Obfuscation is a reviewability concern, not proof of malicious intent.
