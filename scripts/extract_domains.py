#!/usr/bin/env python3
"""Extract literal HTTP(S) hostnames from source text; no network access."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

URL = re.compile(r"""https?://[^\s"'<>]+""")
EXTS = {".js", ".mjs", ".cjs", ".ts", ".json"}

def literal_host(url):
    try:
        host = (urlsplit(url.rstrip("),;.!?")).hostname or "").lower()
    except ValueError:
        return None
    if not host or "$" in host or "{" in host or "}" in host or "<" in host or ">" in host:
        return None
    if not re.fullmatch(r"[a-z0-9.-]+", host) or ".." in host:
        return None
    return host

def extract(root):
    hosts = defaultdict(list)
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in EXTS):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for number, line in enumerate(lines, 1):
            for url in URL.findall(line):
                host = literal_host(url)
                if host:
                    hosts[host].append({"file": str(path.relative_to(root)), "line": number})
    return {"domain_count": len(hosts), "domains": [
        {"host": host, "references": refs} for host, refs in sorted(hosts.items())
    ]}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(extract(args.root), indent=2)
    if args.out:
        args.out.write_text(result + "\n", encoding="utf-8")
    else:
        print(result)

if __name__ == "__main__":
    main()
