# Audit methodology

## Review stages
1. Inventory provider IDs, paths, manifest metadata, and the exact upstream revision.
2. Run static triage for network destinations, credential-like strings, dynamic execution, storage, redirects, cryptography, timeouts, and obfuscation.
3. Manually trace flagged behaviour, reachability, data handled, and necessity.
4. Optionally validate in an isolated disposable environment with explicit scope. The included tools do not do this.
5. Report minimal evidence, confidence, impact, affected revision, and remediation.

## Evidence rules
- Pin claims to a commit SHA and file/line.
- Separate observations from inferences.
- A hardcoded key may be public; validate its intended access model before calling it a secret.
- A domain reference does not establish ownership or malicious intent.
- Obfuscation is a reviewability concern, not proof of malware.
- Promise.race does not itself cancel a request.
- Document false positives and benign explanations.

## Confidence
High: behaviour and impact are directly clear. Medium: behaviour is visible but impact depends on runtime context. Low: heuristic indicator requiring manual confirmation.

## Safe automation
Scripts read local source text only. They do not execute JavaScript, resolve DNS, make HTTP requests, or download remote configuration.
