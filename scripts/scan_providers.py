#!/usr/bin/env python3
"""Heuristic scanner for JavaScript provider source. Never executes provider code."""
import argparse
import json
import re
from pathlib import Path

RULES = [
    ("dynamic-eval", "high", re.compile(r"""(?<!["'])\\beval\\s*\\("""),
     "Possible executable eval call; inspect context and data flow."),
    ("function-constructor", "high", re.compile(r"""(?<!["'])\\b(?:new\\s+)?Function\\s*\\("""),
     "Possible Function constructor; inspect whether executable or a string marker."),
    ("browser-storage", "medium", re.compile(r"""\\b(?:localStorage|sessionStorage|document\\.cookie)\\b"""),
     "Inspect what information is read or written and whether it leaves the device."),
    ("credential-like", "medium", re.compile(r"""(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret)\\s*[:=]\\s*["']?[A-Za-z0-9_./+=-]{12,}"""),
     "Credential-like assignment; validate whether public, restricted, or secret."),
    ("html-sink", "medium", re.compile(r"""\\.innerHTML\\s*="""),
     "HTML assignment sink; trace whether input is trusted or sanitized."),
    ("blocking-wait", "high", re.compile(r"""\\bAtomics\\.wait\\s*\\("""),
     "Synchronous Atomics.wait can block the calling thread."),
    ("remote-github-config", "medium", re.compile(r"""https?://(?:raw\\.githubusercontent\\.com|github\\.com)/[^\\s"']+"""),
     "Remote GitHub dependency; review pinning, integrity, and change control."),
    ("external-decode-reference", "medium", re.compile(r"""(?i)(?:https?://[^\\s"']{0,200}(?:decrypt|decode)|(?:decrypt|decode)[^\\n]{0,120}https?://)"""),
     "Possible external decoder/decryption service; trace transmitted data."),
    ("promise-race-timeout", "low", re.compile(r"""Promise\\.race\\s*\\("""),
     "A timeout race may not cancel the underlying network request."),
    ("abort-timeout", "low", re.compile(r"""AbortSignal\\.timeout\\s*\\("""),
     "Check runtime support and whether cancellation reaches the actual request."),
    ("legacy-hash", "low", re.compile(r"""(?i)\\b(?:md5|sha1)\\b"""),
     "Legacy hash reference; determine whether used for security or protocol compatibility."),
]
EXTS = {".js", ".mjs", ".cjs", ".ts"}

def scan(root: Path):
    findings = []
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in EXTS):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for number, line in enumerate(lines, 1):
            for rule, severity, pattern, note in RULES:
                if pattern.search(line):
                    findings.append({
                        "file": str(path.relative_to(root)), "line": number,
                        "rule": rule, "severity_hint": severity,
                        "evidence": line.strip()[:500], "review_note": note,
                    })
    return findings

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--markdown-out", type=Path)
    args = parser.parse_args()
    findings = scan(args.root)
    report = {
        "root": str(args.root), "finding_count": len(findings),
        "disclaimer": "Heuristic review leads only; not vulnerability or malware verdicts.",
        "findings": findings,
    }
    rendered = json.dumps(report, indent=2)
    if args.json_out:
        args.json_out.write_text(rendered + "\\n", encoding="utf-8")
    else:
        print(rendered)
    if args.markdown_out:
        rows = ["# Static scan results", "", report["disclaimer"], "",
                "| File | Line | Rule | Hint |", "|---|---:|---|---|"]
        rows.extend("| {} | {} | {} | {} |".format(
            item["file"], item["line"], item["rule"], item["severity_hint"])
            for item in findings)
        args.markdown_out.write_text("\\n".join(rows) + "\\n", encoding="utf-8")

if __name__ == "__main__":
    main()
