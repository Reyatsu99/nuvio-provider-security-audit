# External decryption service data flow

**Snapshot:** upstream commit \`3f09a6ff4360498895e622877af7a32212f75038\`.

## Observed service

Three provider implementations use the external host \`enc-dec.app\` in the pinned snapshot:

- AnimeSalt and AnimeDekho call \`https://enc-dec.app/api/dec-abyss\`.
- VidFast uses an obfuscated base URL that statically decodes to \`https://enc-dec.app/api\`, then calls \`/enc-vidfast\` and \`/dec-vidfast\`.

This is a third-party processing dependency. The observation does not establish that the service is malicious or that personal information is sent.

## AnimeSalt and AnimeDekho

Both providers:
1. Fetch the player page from \`playhydrax.com\`.
2. Extract the value assigned to the page's \`datas\` variable.
3. POST that extracted value as JSON \`{"text": ...}\` to \`enc-dec.app/api/dec-abyss\`.
4. Consume the returned \`result.sources\` array.

Evidence:
- [AnimeSalt source, lines 238–264](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/animesalt.js#L238-L264)
- [AnimeDekho source, lines 262–288](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/animedekho.js#L262-L288)

## VidFast

Static decoding of the provider's local string table resolves:
- \`VIDFAST_API\` → \`https://vidfast.vc\`
- \`DECRYPT_API\` → \`https://enc-dec.app/api\`

The request flow is:
1. Fetch a VidFast movie/episode page.
2. Extract an encoded English-language token from the page HTML.
3. Send that token to \`enc-dec.app/api/enc-vidfast?text=...\`.
4. Fetch a server URL returned by the decoder.
5. POST the fetched server response text to \`enc-dec.app/api/dec-vidfast\` as JSON with \`version: "1"\`.
6. Use the returned server list and stream data.

Evidence: [VidFast source, line 1](https://github.com/NuvioPlugin/All-in-One-Nuvio/blob/3f09a6ff4360498895e622877af7a32212f75038/providers/vidfast.js#L1). The file is heavily minified; the local string-table decoder was analysed statically and not executed.

## Security and privacy implications

- The service receives player-page-derived tokens and, for VidFast, text fetched from a returned server URL.
- The service is in the playback resolution path, so its availability and integrity affect playback.
- Returned source URLs should be validated before use.
- The provider code should disclose the external dependency and avoid sending unrelated identifiers or user-specific data.
- The audit did not inspect the service's server-side retention, logging, access controls, or operator practices.

## Recommended controls

1. Document the third-party processor and exact data fields sent.
2. Minimize payloads to only the fields required for decoding.
3. Validate response schema, URL schemes, and destination hosts.
4. Use bounded request timeouts and real cancellation where supported.
5. Provide a safe failure path when the service is unavailable.
6. Reassess the dependency if its domain, API contract, or ownership changes.
