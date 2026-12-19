#!/usr/bin/env python3
"""Fetch pinned Nuvio research sources and generate safe static metadata reports."""
import argparse
import hashlib
import json
import re
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import static_string_table

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "research-sources.json"
OUT = ROOT / "latest"
UA = "NuvioResearchAudit/1.0 (+https://github.com/Reyatsu99/nuvio-provider-security-audit)"
URL_RE = re.compile(r"""https?://[^\s"'<>]+""")
OBF_RE = re.compile(r"\b_0x[0-9a-fA-F]+\b")
RULES = {
    "dynamic_eval": re.compile(r"(?<![\"'])\beval\s*\("),
    "function_constructor": re.compile(r"(?<![\"'])\b(?:new\s+)?Function\s*\("),
    "storage": re.compile(r"\b(?:localStorage|sessionStorage|document\.cookie)\b"),
    "atomics_wait": re.compile(r"\bAtomics\.wait\s*\("),
    "inner_html_assignment": re.compile(r"\.innerHTML\s*="),
    "remote_github_config": re.compile(r"https?://(?:raw\.githubusercontent\.com|github\.com)/[^\s\"']+"),
    "external_decryption_api": re.compile(r"(?i)(?:enc-dec\.app|https?://[^\s\"']{0,200}(?:decrypt|decoder)|\b(?:DECRYPT|DECODER)_API\b)"),
    "promise_race_timeout": re.compile(r"Promise\.race\s*\("),
    "abort_timeout": re.compile(r"AbortSignal\.timeout\s*\("),
    "legacy_hash": re.compile(r"(?i)\b(?:md5|sha1)\b"),
    "crypto": re.compile(r"\b(?:crypto|CryptoJS|subtle)\b"),
    "base64": re.compile(r"\b(?:atob|fromCharCode)\s*\("),
}

def fetch_bytes(url, accept="application/vnd.github+json"):
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urllib.request.urlopen(request, timeout=35) as response:
        return response.read()

def fetch_json(url):
    return json.loads(fetch_bytes(url).decode("utf-8"))

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def read_previous(output, name):
    try:
        return json.loads((output / name).read_text(encoding="utf-8"))
    except Exception:
        return {}

def safe_host(url):
    try:
        host = (urlsplit(url.rstrip("),;.!?")).hostname or "").lower()
    except ValueError:
        return None
    if not host or any(char in host for char in ("$", "{", "}", "<", ">")):
        return None
    if not re.fullmatch(r"[a-z0-9.-]+", host) or ".." in host:
        return None
    return host

def analyze_provider(path, text, blob_sha):
    lines = text.splitlines()
    domains = set()
    for line in lines:
        for url in URL_RE.findall(line):
            host = safe_host(url)
            if host:
                domains.add(host)
    flags = {name: bool(pattern.search(text)) for name, pattern in RULES.items()}
    flags["generated_identifiers"] = len(OBF_RE.findall(text))
    flags["huge_one_line"] = len(lines) <= 2 and len(text) > 4000
    return {
        "filename": path,
        "git_blob_sha": blob_sha,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "bytes": len(text.encode("utf-8")),
        "lines": len(lines),
        "literal_hostnames": sorted(domains),
        "flags": flags,
    }

def git_blob_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def build_change_summary(old_inventory, old_sources, old_domains, inventory, repos, domain_refs, commit_sha):
    old_by_id = {
        item.get("id"): item.get("source", {}).get("git_blob_sha")
        for item in old_inventory.get("providers", [])
    }
    new_by_id = {
        item.get("id"): item.get("source", {}).get("git_blob_sha")
        for item in inventory
    }
    provider_changes = {
        "added": sorted(key for key in new_by_id if key not in old_by_id),
        "removed": sorted(key for key in old_by_id if key not in new_by_id),
        "modified": sorted(key for key in new_by_id if key in old_by_id and new_by_id[key] != old_by_id[key]),
        "unchanged": sorted(key for key in new_by_id if key in old_by_id and new_by_id[key] == old_by_id[key]),
    }
    old_repo_map = {
        key: value.get("latest_commit")
        for key, value in old_sources.get("repositories", {}).items()
    }
    repository_changes = [
        {
            "id": key,
            "repository": value["repository"],
            "previous_commit": old_repo_map.get(key),
            "current_commit": value["latest_commit"],
        }
        for key, value in repos.items()
        if old_repo_map.get(key) != value["latest_commit"]
    ]
    old_hosts = {item.get("host") for item in old_domains.get("domains", [])}
    new_hosts = set(domain_refs)
    return {
        "previous_upstream_commit": old_inventory.get("upstream_commit"),
        "current_upstream_commit": commit_sha,
        "providers": provider_changes,
        "repositories_changed": repository_changes,
        "hostnames_added": sorted(new_hosts - old_hosts),
        "hostnames_removed": sorted(old_hosts - new_hosts),
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    old_inventory = read_previous(output, "provider-inventory.json")
    old_sources = read_previous(output, "sources.json")
    old_domains = read_previous(output, "domain-inventory.json")
    stamp = datetime.now(timezone.utc).isoformat()

    repositories = {}
    for source in config["github_repositories"]:
        full_name = source["repository"]
        api = f"https://api.github.com/repos/{full_name}"
        metadata = fetch_json(api)
        branch = source.get("branch") or metadata["default_branch"]
        commit = fetch_json(f"{api}/commits/{branch}")
        try:
            release = fetch_json(f"{api}/releases/latest")
            latest_release = {
                "tag": release.get("tag_name"),
                "name": release.get("name"),
                "published_at": release.get("published_at"),
                "url": release.get("html_url"),
            }
        except Exception:
            latest_release = None
        repositories[source["id"]] = {
            "repository": full_name,
            "role": source["role"],
            "branch": branch,
            "default_branch": metadata["default_branch"],
            "latest_commit": commit["sha"],
            "commit_date": commit["commit"]["committer"]["date"],
            "commit_url": commit["html_url"],
            "latest_release": latest_release,
            "repository_url": metadata["html_url"],
            "stars": metadata.get("stargazers_count"),
            "forks": metadata.get("forks_count"),
            "updated_at": metadata.get("updated_at"),
        }

    issue_snapshots = []
    for full_name in config.get("github_issue_repositories", []):
        try:
            issues = fetch_json(
                f"https://api.github.com/repos/{full_name}/issues?state=open&sort=updated&direction=desc&per_page=30"
            )
            cleaned = []
            for issue in issues:
                if "pull_request" in issue:
                    continue
                cleaned.append({
                    "number": issue["number"],
                    "title": issue.get("title"),
                    "url": issue.get("html_url"),
                    "state": issue.get("state"),
                    "updated_at": issue.get("updated_at"),
                    "created_at": issue.get("created_at"),
                    "comments": issue.get("comments", 0),
                    "labels": [label.get("name") for label in issue.get("labels", [])],
                })
            issue_snapshots.append({
                "repository": full_name,
                "fetched_at": stamp,
                "open_issues": cleaned,
            })
        except Exception as exc:
            issue_snapshots.append({
                "repository": full_name,
                "fetched_at": stamp,
                "error": str(exc),
                "open_issues": [],
            })

    upstream = config["github_repositories"][0]
    full_name = upstream["repository"]
    upstream_metadata = repositories[upstream["id"]]
    commit_sha = upstream_metadata["latest_commit"]
    branch = upstream_metadata["branch"]
    tree = fetch_json(f"https://api.github.com/repos/{full_name}/git/trees/{commit_sha}?recursive=1")
    tree_entries = {entry["path"]: entry for entry in tree.get("tree", [])}
    raw_base = f"https://raw.githubusercontent.com/{full_name}/{commit_sha}/"
    manifest_bytes = fetch_bytes(raw_base + "manifest.json")
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    providers = manifest.get("scrapers", [])

    inventory = []
    domain_refs = defaultdict(set)
    scan_findings = []
    string_table_findings = []
    errors = []
    for provider in providers:
        filename = provider.get("filename")
        entry = tree_entries.get(filename or "")
        if (
            not filename
            or not filename.startswith("providers/")
            or ".." in Path(filename).parts
            or not entry
            or entry.get("type") != "blob"
        ):
            errors.append({
                "provider_id": provider.get("id"),
                "filename": filename,
                "error": "missing or unsafe path in pinned git tree",
            })
            continue
        try:
            data = fetch_bytes(raw_base + filename)
            source_text = data.decode("utf-8", errors="replace")
            record = analyze_provider(filename, source_text, entry["sha"])
            decoded = static_string_table.decode_source(source_text)
            string_table_findings.append({
                "provider_id": provider.get("id"),
                "file": filename,
                "status": decoded.get("status"),
                "decoder": decoded.get("decoder"),
                "table_length": decoded.get("table_length"),
                "rotation_count": decoded.get("rotation_count", 0),
                "rotation_method": decoded.get("rotation_method", "unsupported"),
                "rotation_verified": decoded.get("rotation_verified", False),
                "table_base64_decoded": decoded.get("table_base64_decoded", False),
                "decoded_call_count": decoded.get("decoded_call_count", 0),
                "decoded_url_hosts": decoded.get("decoded_url_hosts", []),
                "limitations": decoded.get("unresolved", decoded.get("reason")),
            })
            for host in record["literal_hostnames"]:
                domain_refs[host].add(provider.get("id", filename))
            for line_number, line in enumerate(source_text.splitlines(), 1):
                for rule, pattern in RULES.items():
                    if pattern.search(line):
                        scan_findings.append({
                            "provider_id": provider.get("id"),
                            "file": filename,
                            "line": line_number,
                            "rule": rule,
                            "evidence": line.strip()[:350],
                            "severity_hint": "review",
                        })
            inventory.append({
                "id": provider.get("id"),
                "name": provider.get("name"),
                "version": provider.get("version"),
                "author": provider.get("author"),
                "filename": filename,
                "enabled": provider.get("enabled"),
                "supportedTypes": provider.get("supportedTypes"),
                "formats": provider.get("formats"),
                "contentLanguage": provider.get("contentLanguage"),
                "hasSettings": provider.get("hasSettings", False),
                "source": record,
            })
        except Exception as exc:
            errors.append({
                "provider_id": provider.get("id"),
                "filename": filename,
                "error": str(exc),
            })

    # Independently scan additional configured provider manifests. Keep their
    # inventories separate so provider IDs cannot collide with the primary baseline.
    for extra_source in (x for x in config["github_repositories"] if x.get("scan_manifest")):
        extra_name = extra_source["repository"]
        extra_api = f"https://api.github.com/repos/{extra_name}"
        extra_meta = fetch_json(extra_api)
        extra_branch = extra_source.get("branch") or extra_meta["default_branch"]
        extra_commit = fetch_json(f"{extra_api}/commits/{extra_branch}")
        extra_sha = extra_commit["sha"]
        extra_tree = fetch_json(f"{extra_api}/git/trees/{extra_sha}?recursive=1")
        extra_entries = {entry["path"]: entry for entry in extra_tree.get("tree", [])}
        extra_raw = f"https://raw.githubusercontent.com/{extra_name}/{extra_sha}/"
        extra_manifest_bytes = fetch_bytes(extra_raw + "manifest.json")
        extra_manifest = json.loads(extra_manifest_bytes.decode("utf-8"))
        extra_providers = extra_manifest.get("scrapers", [])
        extra_inventory, extra_domains, extra_strings, extra_errors = [], defaultdict(set), [], []
        for item in extra_providers:
            filename = item.get("filename")
            entry = extra_entries.get(filename or "")
            if (not filename or not filename.startswith("providers/") or
                    ".." in Path(filename).parts or not entry or entry.get("type") != "blob"):
                extra_errors.append({"provider_id": item.get("id"), "filename": filename,
                                     "error": "missing or unsafe path in pinned git tree"})
                continue
            try:
                raw_data = fetch_bytes(extra_raw + filename)
                source_text = raw_data.decode("utf-8", errors="replace")
                rec = analyze_provider(filename, source_text, entry["sha"])
                decoded = static_string_table.decode_source(source_text)
                extra_inventory.append({
                    "id": item.get("id"), "name": item.get("name"), "version": item.get("version"),
                    "author": item.get("author"), "filename": filename, "enabled": item.get("enabled"),
                    "supportedTypes": item.get("supportedTypes"), "formats": item.get("formats"),
                    "contentLanguage": item.get("contentLanguage"), "source": rec,
                })
                for host in rec["literal_hostnames"]:
                    extra_domains[host].add(item.get("id", filename))
                extra_strings.append({
                    "provider_id": item.get("id"), "file": filename, "status": decoded.get("status"),
                    "table_length": decoded.get("table_length"),
                    "rotation_count": decoded.get("rotation_count", 0),
                    "rotation_method": decoded.get("rotation_method", "unsupported"),
                    "rotation_verified": decoded.get("rotation_verified", False),
                    "decoded_call_count": decoded.get("decoded_call_count", 0),
                    "decoded_url_hosts": decoded.get("decoded_url_hosts", []),
                    "limitations": decoded.get("unresolved", decoded.get("reason")),
                })
            except Exception as exc:
                extra_errors.append({"provider_id": item.get("id"), "filename": filename, "error": str(exc)})
        prefix = extra_source["id"].replace("/", "_")
        write_json(output / f"{prefix}-provider-inventory.json", {
            "generated_at": stamp, "upstream_repository": extra_name, "upstream_branch": extra_branch,
            "upstream_commit": extra_sha, "manifest_git_blob_sha": git_blob_sha(extra_manifest_bytes),
            "manifest_name": extra_manifest.get("name"), "manifest_version": extra_manifest.get("version"),
            "provider_count": len(extra_providers), "enabled_count": sum(bool(x.get("enabled")) for x in extra_providers),
            "provider_files_scanned": len(extra_inventory), "providers": extra_inventory, "scan_errors": extra_errors,
        })
        write_json(output / f"{prefix}-domain-inventory.json", {
            "generated_at": stamp, "upstream_repository": extra_name, "upstream_commit": extra_sha,
            "provider_files_scanned": len(extra_inventory), "unique_literal_hostnames": len(extra_domains),
            "domains": [{"host": h, "provider_count": len(ids), "providers": sorted(ids)}
                        for h, ids in sorted(extra_domains.items())],
            "extraction_note": "Literal HTTP(S) hostnames only; constructed and encoded destinations may be missed.",
        })
        write_json(output / f"{prefix}-string-table-summary.json", {
            "generated_at": stamp, "upstream_repository": extra_name, "upstream_commit": extra_sha,
            "provider_files_examined": len(extra_strings),
            "providers_with_supported_tables": sum(x.get("status") in {"partial", "table_extracted_no_calls"} for x in extra_strings),
            "providers_with_decoded_calls": sum(bool(x.get("decoded_call_count")) for x in extra_strings),
            "providers": extra_strings,
        })
        (output / f"{prefix}-README.md").write_text(
            "# " + extra_manifest.get("name", extra_name) + " static audit snapshot\\n\\n"
            + "- Repository: " + extra_name + "\\n"
            + "- Branch: " + extra_branch + "\\n"
            + "- Commit: " + extra_sha + "\\n"
            + "- Manifest entries: " + str(len(extra_providers)) + "\\n"
            + "- Provider files scanned: " + str(len(extra_inventory)) + "/" + str(len(extra_providers)) + "\\n"
            + "- Literal hosts: " + str(len(extra_domains)) + "\\n"
            + "- Static string tables supported: " + str(sum(x.get("status") in {"partial", "table_extracted_no_calls"} for x in extra_strings)) + "\\n"
            + "- Fetch errors: " + str(len(extra_errors)) + "\\n\\n"
            + "See the provider, domain and string-table JSON reports in this folder. Provider source was read as text only; it was not executed and endpoints were not probed.\\n",
            encoding="utf-8",
        )

    rule_summary = {}
    for rule in RULES:
        ids = sorted({item["provider_id"] for item in scan_findings if item["rule"] == rule})
        rule_summary[rule] = {"provider_count": len(ids), "providers": ids}
    for rule in ("generated_identifiers", "huge_one_line"):
        ids = sorted(item["id"] for item in inventory if item["source"]["flags"].get(rule))
        rule_summary[rule] = {"provider_count": len(ids), "providers": ids}

    domain_report = {
        "generated_at": stamp,
        "upstream_commit": commit_sha,
        "provider_files_scanned": len(inventory),
        "unique_literal_hostnames": len(domain_refs),
        "extraction_note": "Literal HTTP(S) hostnames only. Template placeholders are excluded. Constructed, encoded, relative and remote-config destinations may be missed. Presence is not a trust verdict.",
        "domains": [
            {"host": host, "provider_count": len(ids), "providers": sorted(ids)}
            for host, ids in sorted(domain_refs.items())
        ],
    }
    changes = build_change_summary(
        old_inventory, old_sources, old_domains, inventory, repositories, domain_refs, commit_sha
    )
    summary = {
        "generated_at": stamp,
        "upstream_commit": commit_sha,
        "manifest_provider_count": len(providers),
        "provider_files_scanned": len(inventory),
        "enabled_count": sum(bool(item.get("enabled")) for item in providers),
        "unique_literal_hostnames": len(domain_refs),
        "pattern_hits_by_rule": rule_summary,
        "scan_errors": errors,
        "changes": changes,
        "limitations": [
            "Regex-based triage, not AST analysis or complete data-flow analysis.",
            "No provider JavaScript is executed and no provider website/API is contacted.",
            "A pattern match is a review lead, not a vulnerability or malware verdict.",
            "Community repositories and Reddit posts are not authoritative unless independently verified.",
        ],
    }

    write_json(output / "sources.json", {
        "generated_at": stamp,
        "repositories": repositories,
        "upstream_tree_sha": tree.get("sha"),
    })
    write_json(output / "github-issues.json", {
        "generated_at": stamp,
        "repositories": issue_snapshots,
    })
    write_json(output / "provider-inventory.json", {
        "generated_at": stamp,
        "upstream_repository": full_name,
        "upstream_branch": branch,
        "upstream_commit": commit_sha,
        "manifest_git_blob_sha": git_blob_sha(manifest_bytes),
        "manifest_name": manifest.get("name"),
        "manifest_version": manifest.get("version"),
        "provider_count": len(providers),
        "enabled_count": summary["enabled_count"],
        "provider_files_scanned": len(inventory),
        "providers": inventory,
        "scan_errors": errors,
    })
    write_json(output / "domain-inventory.json", domain_report)
    write_json(output / "scan-summary.json", summary)
    write_json(output / "source-scan-findings.json", {
        "generated_at": stamp,
        "upstream_commit": commit_sha,
        "finding_count": len(scan_findings),
        "findings": scan_findings,
    })
    write_json(output / "string-table-summary.json", {
        "generated_at": stamp,
        "upstream_commit": commit_sha,
        "tool_version": 2,
        "execution": "none",
        "provider_files_examined": len(string_table_findings),
        "providers_with_supported_tables": sum(x.get("status") in {"partial", "table_extracted_no_calls"} for x in string_table_findings),
        "providers_with_decoded_calls": sum(bool(x.get("decoded_call_count")) for x in string_table_findings),
        "decoded_url_hosts": sorted({h.get("host") for x in string_table_findings for h in x.get("decoded_url_hosts", []) if h.get("host")}),
        "providers": string_table_findings,
        "interpretation": "Static partial resolution only. Decoded string contents are intentionally omitted from this committed summary; call reachability and unresolved bootstrap logic require manual review.",
    })
    string_table_md = [
        "# Static string-table triage",
        "",
        "Generated: " + stamp,
        "Upstream commit: " + commit_sha,
        "",
        "- Provider files examined: " + str(len(string_table_findings)),
        "- Providers with supported tables: " + str(sum(x.get("status") in {"partial", "table_extracted_no_calls"} for x in string_table_findings)),
        "- Providers with decoded call sites: " + str(sum(bool(x.get("decoded_call_count")) for x in string_table_findings)),
        "- Distinct decoded URL hosts: " + str(len({h.get("host") for x in string_table_findings for h in x.get("decoded_url_hosts", []) if h.get("host")})),
        "",
        "| Provider | Status | Table entries | Rotation | Verified | Decoded calls | Decoded URL hosts |",
        "|---|---|---:|---:|:---:|---:|---|",
    ]
    for item in sorted(string_table_findings, key=lambda x: str(x.get("provider_id", "" )).lower()):
        hosts = ", ".join(h.get("host", "") for h in item.get("decoded_url_hosts", [])) or "—"
        table_size = str(item.get("table_length") or "—")
        rotation = str(item.get("rotation_count", 0)) if item.get("rotation_method") != "unsupported" else "—"
        verified = "yes" if item.get("rotation_verified") else "no"
        string_table_md.append(
            "| " + str(item.get("provider_id", "unknown")) + " | " + str(item.get("status", "unknown")) +
            " | " + table_size + " | " + rotation + " | " + verified + " | " +
            str(item.get("decoded_call_count", 0)) + " | " + hosts + " |"
        )
    string_table_md.extend([
        "",
        "Decoded strings are not proof of reachability or runtime behavior. This report contains hostnames only, not full decoded string contents. See [the methodology](../docs/static-string-table-tool.md).",
        "",
    ])
    (output / "string-table-summary.md").write_text("\n".join(string_table_md), encoding="utf-8")
    write_json(output / "change-summary.json", {"generated_at": stamp, **changes})

    markdown = [
        "# Change summary",
        "",
        "Previous upstream commit: " + (changes["previous_upstream_commit"] or "(no previous snapshot)"),
        "Current upstream commit: " + commit_sha,
        "",
        "Providers added: " + str(len(changes["providers"]["added"])),
        "Providers removed: " + str(len(changes["providers"]["removed"])),
        "Providers modified: " + str(len(changes["providers"]["modified"])),
        "Providers unchanged: " + str(len(changes["providers"]["unchanged"])),
        "Repositories with new commits: " + str(len(changes["repositories_changed"])),
        "Literal hostnames added: " + str(len(changes["hostnames_added"])),
        "Literal hostnames removed: " + str(len(changes["hostnames_removed"])),
        "",
    ]
    for label in ("added", "removed", "modified"):
        markdown.extend(["## Providers " + label, ""])
        markdown.extend("- " + name for name in changes["providers"][label])
        if not changes["providers"][label]:
            markdown.append("- None")
        markdown.append("")
    markdown.extend(["## Repository commits", ""])
    for item in changes["repositories_changed"]:
        markdown.append(
            "- " + item["repository"] + ": " +
            (item["previous_commit"] or "(new)") + " -> " + item["current_commit"]
        )
    if not changes["repositories_changed"]:
        markdown.append("- None")
    (output / "change-summary.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")

    (output / "README.md").write_text(
        "# Latest automated research snapshot\n\n"
        + "- Generated: " + stamp + "\n"
        + "- Upstream commit: " + commit_sha + "\n"
        + "- Providers scanned: " + str(len(inventory)) + "/" + str(len(providers)) + "\n"
        + "- Literal hostnames: " + str(len(domain_refs)) + "\n"
        + "- Fetch errors: " + str(len(errors)) + "\n\n"
        + "## Reports\n\n"
        + "- [Provider inventory](provider-inventory.json)\n"
        + "- [Domain inventory](domain-inventory.json)\n"
        + "- [Static scan summary](scan-summary.json)\n"
        + "- [Source-level pattern findings](source-scan-findings.json)\n"
        + "- [Static string-table summary](string-table-summary.json)\n"
        + "- [Readable string-table report](string-table-summary.md)\n"
        + "- [Provider and source changes](change-summary.md)\n"
        + "- [GitHub issues](github-issues.json)\n"
        + "- [Reddit digest](reddit/README.md)\n\n"
        + "Provider code was downloaded as text only. It was not executed; no provider endpoints were probed. "
        + "A pattern match is a review lead, not a vulnerability or malware verdict.\n",
        encoding="utf-8",
    )
    if errors:
        raise SystemExit(f"Snapshot incomplete: {len(errors)} provider fetch errors; reports were still written.")
    print(json.dumps({
        "upstream_commit": commit_sha,
        "providers": len(inventory),
        "domains": len(domain_refs),
        "repositories_changed": len(changes["repositories_changed"]),
        "provider_changes": changes["providers"],
    }, indent=2))

if __name__ == "__main__":
    main()
