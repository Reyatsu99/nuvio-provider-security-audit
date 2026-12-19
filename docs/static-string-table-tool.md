# Static string-table triage tool

`scripts/static_string_table.py` extracts direct literal string arrays and resolves a narrow obfuscator pattern: a decoder subtracts a constant from a numeric argument and indexes a zero-argument table function.

## Run

```bash
python3 scripts/static_string_table.py providers/vidfast.js --out vidfast-strings.json
python3 scripts/static_string_table.py providers/ --out string-table-triage.json
```

## Safety

- Reads JavaScript as text only; never imports, executes, evaluates or instruments it.
- Does not call `eval` or `Function`, use a JavaScript runtime, resolve DNS, make HTTP requests, or probe endpoints.
- Does not execute array-rotation/bootstrap loops.
- Does not resolve computed expressions or dynamic table members.
- Reports unsupported patterns instead of guessing.

## Limitations

This is a conservative first-stage triage tool, not a general JavaScript deobfuscator. Many obfuscators rotate string tables at runtime or hide them behind wrappers, arithmetic, concatenation or computed calls. Those patterns remain unresolved. A recovered string is only a literal mapping; it does not prove that the call is reachable or executed. `rotation_applied` is always false. Never treat partial output as a complete set of runtime strings.
