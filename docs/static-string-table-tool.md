# Static string-table triage tool

The tool performs bounded, static-only recovery of JavaScript string-table mappings. It never executes provider code.

## Run

```bash
python3 scripts/static_string_table.py providers/vidfast.js --out vidfast-strings.json
python3 scripts/static_string_table.py providers/ --out string-table-triage.json
python3 -m unittest discover -s tests -v
```

## Supported patterns

- Direct literal string arrays returned by named functions.
- Named decoders that subtract a constant from an index and read the table.
- Numeric decoder arguments using a restricted arithmetic grammar (integer literals, parentheses, unary +/- and +, -, *, integer division, modulo).
- Literal-bounded `for` loops that repeatedly call the table's `push(shift())` rotation idiom, including bracket notation for those two methods.
- A constrained common obfuscator IIFE checksum pattern: it tries each possible array rotation and accepts only a rotation whose `parseInt(decoder(...))` arithmetic matches the literal target. Numeric properties in a local constant object and simple decoder aliases are supported.
- Decoding the common obfuscator's custom Base64 alphabet (lowercase, uppercase, digits, `+`, `/`) when the expected `decodeURIComponent` / `fromCharCode` / `charAt` / `indexOf` helper markers are present.
- Decoder aliases at call sites and numeric object-property arguments when their values are literal constants.
- Extraction of HTTP(S) hostnames from decoded call-site strings.

## Latest upstream snapshot

At the recorded snapshot (`3f09a6ff4360498895e622877af7a32212f75038`), the resolver examined all 66 provider files, extracted tables and decoded call-site strings for 51, and checksum-verified a rotation for those 51. It recovered 59 candidate HTTP(S) hostnames before the follow-up hostname syntax filter. The committed machine-readable results are in [`latest/string-table-summary.json`](../latest/string-table-summary.json). This is not proof that every decoded string is reachable or used at runtime.

## Safety and interpretation

- Reads JavaScript as text only; never imports, executes, evaluates or instruments it.
- No `eval`, `Function`, JavaScript runtime, DNS, HTTP requests, or endpoint probes.
- The numeric evaluator uses a strict Python AST allowlist. Names, calls, attributes, strings, booleans, and arbitrary expressions are rejected.
- Only statically recognized rotation idioms are modelled. For checksum loops, the checksum expression is parsed as a restricted AST and evaluated against candidate table rotations; no loop body or provider code is executed. Other while-loop checksum shapes, dynamic bounds, indirect calls, concatenation, nested object expressions, and arbitrary expressions remain unresolved. The supported checksum form is intentionally narrow.
- A decoded string is not proof that the call is reachable or executed. Host extraction reports only strings found at recognized decoder call sites; it is not a complete network-destination inventory.
- The report includes the rotation method and unresolved-scope note. Review source context before making security claims.

This is a triage aid, not a general JavaScript deobfuscator or malware detector. Unsupported patterns are reported rather than guessed.
