# Deep review: MovieBox and VidFast (static triage)

**Review basis:** `NuvioPlugin/All-in-One-Nuvio` at commit `3f09a6ff4360498895e622877af7a32212f75038` (19 December 2026 snapshot). This is source-only static analysis. Provider code was not executed, endpoints were not probed, and no playback session was initiated.

## Executive summary

| Provider | Source form | Review result | Confidence |
|---|---|---|---|
| MovieBox | Readable bundled JavaScript, ~29.7 KB | Clear protocol emulation, anonymous bearer-token flow, HMAC-MD5 request signing, embedded API constants/keys, randomized Android device identity, multi-host fallback | High for source observations; no claim about server-side handling |
| VidFast | Heavily obfuscated bundled JavaScript, ~12.8 KB | Fetches a provider URL and parses HLS master-playlist variants; contains a second decryption-service URL and stream-formatting logic, but obfuscated string mapping prevents reliable attribution of all destinations from this pass | Medium/low for full behavior |

## MovieBox: confirmed source observations

Source: [providers/moviebox.js at audited commit](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/moviebox.js)

1. **Multiple first-party-looking API hosts are configured.** The bundle defines `api3.aoneroom.com` as its initial API base, `moviebox.ph` as player base, and a host pool including `api6`, `api5`, `api4`, `api4sg`, and `api3.aoneroom.com`.
2. **Anonymous bearer token acquisition.** The code requests a token from `apig.inmoviebox.com`, reads an `x-user` response header, parses its JSON, and extracts a token. Subsequent requests attach `Authorization: Bearer <token>`. This appears to be an anonymous application protocol flow, not a user account credential in the inspected code.
3. **Request-signing logic.** The bundle includes CryptoJS, MD5 and HMAC-MD5 helpers, Base64-encoded key constants, and a generated client-token header based on a timestamp and reversed-timestamp MD5. These are protocol compatibility mechanisms; their presence alone does not establish malicious behavior.
4. **Device identity emulation.** A fixed Android package/version identity is declared, while brand/model values are selected from a list of Samsung, Xiaomi, OnePlus, Google and Realme models. This emulates a mobile client profile. It does not prove that the provider reads the user's actual device identifiers.
5. **TMDB key is embedded.** The bundle contains a literal TMDB API key. Treat it as a shared/exposed client key, not a secret. Its presence is a key-management concern but not proof of abuse.
6. **Host fallback and response parsing.** Requests are retried across configured API hosts for selected failure statuses, and successful response text is parsed as JSON. This increases resilience but also means the provider's network trust boundary includes each configured host.
7. **No direct evidence in the reviewed file of arbitrary local file access, credential harvesting, or a user-account password collection flow.** This is a bounded source observation, not a guarantee about remote servers or future versions.

The static string-table resolver reports MovieBox as unsupported because this file does not expose the recognized obfuscated table/decoder pattern. That is expected for this readable source and is not a security finding; the MovieBox observations above come from direct static source review.

### MovieBox risk interpretation

- **Moderate supply-chain / privacy review priority:** provider requests disclose ordinary request metadata and interact with third-party MovieBox infrastructure. The anonymous token and device-emulation behavior should be documented for users.
- **Low confidence of malicious intent:** no observed evidence in this file proves exfiltration of personal account credentials or actual device identifiers.
- **Key hygiene:** the embedded TMDB key and protocol-signing constants are recoverable by anyone with the source. Do not treat them as private secrets.

## VidFast: confirmed source observations and limits

Source: [providers/vidfast.js at audited commit](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/vidfast.js)

1. The file is a compact obfuscated bundle with a string-array rotation/bootstrap routine and indexed string decoder. Names and URL constants are hidden behind that mapping.
2. The source declares separate `VIDFAST_API` and `DECRYPT_API` constants, plus a request header object containing a VidFast referer and user-agent / X-Requested-With fields.
3. A function fetches a supplied URL, reads its text, parses HLS `#EXT-X-STREAM-INF` entries and constructs variant URLs from the playlist base path. This is consistent with HLS quality extraction.
4. The provider also contains a decryption-related flow and quality-name formatting logic. The static-only resolver recovered its 80-entry table, verified rotation count **41**, and resolved 82 decoder call sites. Decoded URL call sites include `https://vidfast.vc` and `https://enc-dec.app/api`. This confirms the decryption-service hostname is present in a decoded call site, but does not establish the exact payload, sensitive-data content, or runtime reachability.
5. The visible fetch/playlist logic logs a URL-related message. Whether the logged URL contains a token or other sensitive parameter depends on the caller and decoded constants; this remains to be checked.

### VidFast next review step

The string table is now resolved statically. Next, inspect the decryption request payload and response handling, identify which values are passed to `enc-dec.app`, and check whether tokens or user-specific values enter logs. Do not execute the provider bundle or contact either service.

## Method and limitations

- Source retrieved from the pinned upstream commit above; file hashes were cross-checked against the repository inventory snapshot.
- No provider code was run, evaluated, imported, or instrumented.
- No remote endpoint was contacted. Hostnames and request behavior are source-level observations only.
- Minification/obfuscation is a reviewability problem, not evidence of malware.
- This review does not establish endpoint ownership, TLS configuration, server-side retention, legality, or whether current services still behave as their source suggests.

## Action items

- [x] Build and test a static-only string-table resolver; VidFast's rotation and decoded call sites are now reported.
- [x] Resolve the VidFast API and decryption-service hostnames from decoded call-site strings without network requests.
- [ ] Trace all values sent to the decryption service and all logged URL fragments.
- [ ] Add source-level regression checks for embedded API keys, token headers, and external service destinations.
- [ ] Keep the 51 compressed/obfuscated provider files marked as not fully audited until each has an individual review record.
