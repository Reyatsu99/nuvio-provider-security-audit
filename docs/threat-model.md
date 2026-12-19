# Threat model

## Assets
- User privacy and account/session data.
- Device integrity and availability.
- Playback metadata and provider credentials.
- Integrity of provider code and remotely supplied configuration.
- Reliability and provenance of source URLs.

## Trust boundaries
- Nuvio host application and provider runtime.
- Provider JavaScript and third-party libraries.
- Provider-controlled domains and APIs.
- Remote configuration repositories/CDNs.
- External resolver, decoder, and proxy services.

## Review questions
- Does code transmit identifiers, cookies, tokens, or user-derived metadata to third parties?
- Are remote scripts/configuration trusted without pinning or integrity checks?
- Are credentials embedded, logged, or sent to unintended hosts?
- Can untrusted strings reach eval, Function, or HTML injection sinks?
- Are redirects and returned URLs constrained to expected schemes/hosts?
- Can synchronous waits or unbounded loops block or exhaust the host?
- Are third-party services disclosed and necessary?

## Out of scope
This project does not assess the legal status of content sources, guarantee endpoint availability, or prove a provider malware-free. Static scans cannot establish runtime data flows on their own.
