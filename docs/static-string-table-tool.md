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
- Extraction of HTTP(S) hostnames from decoded call-site strings.

## Safety and interpretation

- Reads JavaScript as text only; never imports, executes, evaluates or instruments it.
- No `eval`, `Function`, JavaScript runtime, DNS, HTTP requests, or endpoint probes.
- The numeric evaluator uses a strict Python AST allowlist. Names, calls, attributes, strings, booleans, and arbitrary expressions are rejected.
- Only a statically bounded loop whose body matches the exact table rotation idiom is modelled. While-loop checksum bootstraps, aliases, dynamic bounds, indirect calls, concatenation, and arbitrary expressions remain unresolved.
- A decoded string is not proof that the call is reachable or executed. Host extraction reports only strings found at recognized decoder call sites; it is not a complete network-destination inventory.
- The report includes the rotation method and unresolved-scope note. Review source context before making security claims.

This is a triage aid, not a general JavaScript deobfuscator or malware detector. Unsupported patterns are reported rather than guessed.
