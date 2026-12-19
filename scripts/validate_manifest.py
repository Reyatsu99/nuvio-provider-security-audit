#!/usr/bin/env python3
"""Validate a Nuvio-style manifest against a local provider source checkout."""
import argparse
import json
from pathlib import Path

def validate(root: Path):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    providers = manifest.get("scrapers", [])
    ids = [p.get("id") for p in providers]
    paths = [p.get("filename") for p in providers]
    issues = []
    for value in sorted({x for x in ids if x is not None and ids.count(x) > 1}):
        issues.append({"rule": "duplicate-id", "value": value})
    for value in sorted({x for x in paths if x is not None and paths.count(x) > 1}):
        issues.append({"rule": "duplicate-filename", "value": value})
    for provider in providers:
        pid = provider.get("id", "<missing-id>")
        filename = provider.get("filename")
        if not filename:
            issues.append({"rule": "missing-filename", "provider": pid})
        elif not (root / filename).is_file():
            issues.append({"rule": "missing-provider-file", "provider": pid, "filename": filename})
        if not provider.get("formats"):
            issues.append({"rule": "missing-formats", "provider": pid})
        for language in provider.get("contentLanguage", []):
            if language != language.lower():
                issues.append({"rule": "non-lowercase-language-tag", "provider": pid, "value": language})
    return {
        "manifest": manifest.get("name"),
        "provider_count": len(providers),
        "enabled_count": sum(bool(p.get("enabled")) for p in providers),
        "issue_count": len(issues),
        "issues": issues,
        "disclaimer": "Structural checks only; this does not validate runtime compatibility or language-code semantics.",
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(validate(args.root), indent=2)
    if args.out:
        args.out.write_text(result + "\n", encoding="utf-8")
    else:
        print(result)

if __name__ == "__main__":
    main()
