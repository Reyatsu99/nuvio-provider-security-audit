# Initial observations

**Evidence status:** preliminary manual static review from the prior audit session. Re-fetch and verify each file against a recorded upstream commit before treating these as release-grade findings. No live endpoint testing was performed.

## Reviewability
A substantial portion of the provider set was found to be compressed into very long physical lines and to use generated identifiers such as _0x..._. This raises manual review cost but is not evidence of malicious intent.

## Remote configuration and supply-chain boundary
The earlier review observed provider code obtaining domain/configuration values from separate GitHub repositories for groups of providers (including 4KHDHub, HDHub4U, MoviesDrive, MoviesMod, UHDMovies, FibWatch, Cineby, Goated, VidRock, Movix, Nakios, Purstream, and ZinkMovies). A change to remote configuration may alter destinations without changing the provider file. Review pinning, authentication, validation, and host constraints.

## Embedded API credentials
TMDB API-key strings were observed in multiple providers. Treat this as credential hygiene and quota-abuse exposure until key type, restrictions, and intended public use are confirmed. One reviewed 4KHDHub request path appeared to log a full request URL containing the key.

## External decoding services
AnimeSalt and AnimeDekho referenced an external decoder service. Review what data is sent, whether identifiers or source URLs are included, response validation, and service failure behaviour.

## Provider-specific triage
- **MovieBox:** anonymous bearer-token use, request signing/crypto configuration, API host fallbacks, and Android-device/user-agent emulation were observed. These are protocol observations, not proof of tracking.
- **NetMirror:** a fallback path included synchronous waiting/busy-wait behaviour; if reached on the runtime thread, it may block the host.
- **AnimeSalt / AnimeDekho:** stream probes used a short timeout; verify cancellation and runtime support.
- **DesiFlix:** a Promise.race timeout was observed; racing a promise does not itself abort the underlying request.
- **Peachify / VixSrc:** very large bundled or obfuscated files require dependency separation and manual tracing.
- **VidSrc / VidLink:** external embed/API and resolver/decryption paths warrant destination validation and third-party data-flow review.

## Next work
Capture upstream commit SHA and hashes; deobfuscate provider-specific logic while separating vendored libraries; build a complete domain inventory; add scanner fixtures; revalidate each observation against current source before assigning severity.
