#!/usr/bin/env python3
"""Fetch pinned Nuvio research sources and generate safe static metadata reports."""
import argparse, hashlib, json, re, urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/"config"/"research-sources.json"
OUT=ROOT/"latest"
UA="NuvioResearchAudit/1.0 (+https://github.com/Reyatsu99/nuvio-provider-security-audit)"
URL_RE=re.compile(r"""https?://[^\s"'<>]+""")
OBF_RE=re.compile(r"\b_0x[0-9a-fA-F]+\b")
RULES={
 "dynamic_eval":re.compile(r"(?<![\"'])\beval\s*\("),
 "function_constructor":re.compile(r"(?<![\"'])\b(?:new\s+)?Function\s*\("),
 "storage":re.compile(r"\b(?:localStorage|sessionStorage|document\.cookie)\b"),
 "atomics_wait":re.compile(r"\bAtomics\.wait\s*\("),
 "inner_html_assignment":re.compile(r"\.innerHTML\s*="),
 "remote_github_config":re.compile(r"https?://(?:raw\.githubusercontent\.com|github\.com)/[^\s\"']+"),
 "external_decryption_api":re.compile(r"(?i)(?:enc-dec\.app|https?://[^\s\"']{0,200}(?:decrypt|decoder)|\b(?:DECRYPT|DECODER)_API\b)"),
 "promise_race_timeout":re.compile(r"Promise\.race\s*\("),
 "abort_timeout":re.compile(r"AbortSignal\.timeout\s*\("),
 "legacy_hash":re.compile(r"(?i)\b(?:md5|sha1)\b"),
 "crypto":re.compile(r"\b(?:crypto|CryptoJS|subtle)\b"),
 "base64":re.compile(r"\b(?:atob|fromCharCode)\s*\("),
}
def fetch_bytes(url,accept="application/vnd.github+json"):
 req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":accept})
 with urllib.request.urlopen(req,timeout=35) as response:return response.read()
def fetch_json(url):return json.loads(fetch_bytes(url).decode("utf-8"))
def write_json(path,value):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
def safe_host(url):
 try:host=(urlsplit(url.rstrip("),;.!?")).hostname or "").lower()
 except ValueError:return None
 if not host or "$" in host or "{" in host or "}" in host or "<" in host or ">" in host:return None
 if not re.fullmatch(r"[a-z0-9.-]+",host) or ".." in host:return None
 return host
def analyze_provider(path,text,blob_sha):
 lines=text.splitlines();domains=set()
 for line in lines:
  for url in URL_RE.findall(line):
   host=safe_host(url)
   if host:domains.add(host)
 flags={name:bool(pattern.search(text)) for name,pattern in RULES.items()}
 flags["generated_identifiers"]=len(OBF_RE.findall(text));flags["huge_one_line"]=len(lines)<=2 and len(text)>4000
 return {"filename":path,"git_blob_sha":blob_sha,"sha256":hashlib.sha256(text.encode()).hexdigest(),"bytes":len(text.encode()),
  "lines":len(lines),"literal_hostnames":sorted(domains),"flags":flags}
def git_blob_sha(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def main():
 parser=argparse.ArgumentParser();parser.add_argument("--config",type=Path,default=CONFIG);parser.add_argument("--output",type=Path,default=OUT);args=parser.parse_args()
 config=json.loads(args.config.read_text(encoding="utf-8"));output=args.output;output.mkdir(parents=True,exist_ok=True)
 stamp=datetime.now(timezone.utc).isoformat();repos={}
 for source in config["github_repositories"]:
  full=source["repository"];api=f"https://api.github.com/repos/{full}";meta=fetch_json(api)
  branch=source.get("branch") or meta["default_branch"];commit=fetch_json(f"{api}/commits/{branch}")
  repos[source["id"]]={"repository":full,"role":source["role"],"branch":branch,"default_branch":meta["default_branch"],
   "latest_commit":commit["sha"],"commit_date":commit["commit"]["committer"]["date"],"commit_url":commit["html_url"],
   "repository_url":meta["html_url"],"stars":meta.get("stargazers_count"),"forks":meta.get("forks_count"),"updated_at":meta.get("updated_at")}
 upstream=config["github_repositories"][0];full=upstream["repository"];commit_sha=repos[upstream["id"]]["latest_commit"]
 tree=fetch_json(f"https://api.github.com/repos/{full}/git/trees/{commit_sha}?recursive=1")
 tree_entries={e["path"]:e for e in tree.get("tree",[])};raw_base=f"https://raw.githubusercontent.com/{full}/{commit_sha}/"
 manifest_bytes=fetch_bytes(raw_base+"manifest.json");manifest=json.loads(manifest_bytes.decode("utf-8"));providers=manifest.get("scrapers",[])
 inventory=[];domain_refs=defaultdict(set);scan_findings=[];errors=[]
 for provider in providers:
  filename=provider.get("filename");entry=tree_entries.get(filename or "")
  if not filename or not filename.startswith("providers/") or ".." in Path(filename).parts or not entry or entry.get("type")!="blob":
   errors.append({"provider_id":provider.get("id"),"filename":filename,"error":"missing file in pinned git tree"});continue
  try:
   data=fetch_bytes(raw_base+filename);source_text=data.decode("utf-8",errors="replace");record=analyze_provider(filename,source_text,entry["sha"])
   for host in record["literal_hostnames"]:domain_refs[host].add(provider.get("id",filename))
   for line_no,line in enumerate(source_text.splitlines(),1):
    for rule,pattern in RULES.items():
     if pattern.search(line):scan_findings.append({"provider_id":provider.get("id"),"file":filename,"line":line_no,"rule":rule,"evidence":line.strip()[:350],"severity_hint":"review"})
   inventory.append({"id":provider.get("id"),"name":provider.get("name"),"version":provider.get("version"),"author":provider.get("author"),
    "filename":filename,"enabled":provider.get("enabled"),"supportedTypes":provider.get("supportedTypes"),"formats":provider.get("formats"),
    "contentLanguage":provider.get("contentLanguage"),"hasSettings":provider.get("hasSettings",False),"source":record})
  except Exception as exc:errors.append({"provider_id":provider.get("id"),"filename":filename,"error":str(exc)})
 rule_summary={}
 for rule in RULES:
  ids=sorted({f["provider_id"] for f in scan_findings if f["rule"]==rule});rule_summary[rule]={"provider_count":len(ids),"providers":ids}
 for rule in ("generated_identifiers","huge_one_line"):
  ids=sorted(p["id"] for p in inventory if p["source"]["flags"].get(rule));rule_summary[rule]={"provider_count":len(ids),"providers":ids}
 domain_report={"generated_at":stamp,"upstream_commit":commit_sha,"provider_files_scanned":len(inventory),"unique_literal_hostnames":len(domain_refs),
  "extraction_note":"Literal HTTP(S) hostnames only. Template placeholders are excluded. Constructed, encoded, relative and remote-config destinations may be missed. Presence is not a trust verdict.",
  "domains":[{"host":h,"provider_count":len(ids),"providers":sorted(ids)} for h,ids in sorted(domain_refs.items())]}
 summary={"generated_at":stamp,"upstream_commit":commit_sha,"manifest_provider_count":len(providers),"provider_files_scanned":len(inventory),
  "enabled_count":sum(bool(p.get("enabled")) for p in providers),"unique_literal_hostnames":len(domain_refs),"pattern_hits_by_rule":rule_summary,"scan_errors":errors,
  "limitations":["Regex-based triage, not AST analysis or complete data-flow analysis.","No provider JavaScript is executed and no provider website/API is contacted.",
  "A pattern match is a review lead, not a vulnerability or malware verdict.","Community repositories and Reddit posts are not authoritative unless independently verified."]}
 write_json(output/"sources.json",{"generated_at":stamp,"repositories":repos,"upstream_tree_sha":tree.get("sha")})
 write_json(output/"provider-inventory.json",{"generated_at":stamp,"upstream_repository":full,"upstream_branch":upstream["branch"],
  "upstream_commit":commit_sha,"manifest_git_blob_sha":git_blob_sha(manifest_bytes),"manifest_name":manifest.get("name"),
  "manifest_version":manifest.get("version"),"provider_count":len(providers),"enabled_count":summary["enabled_count"],
  "provider_files_scanned":len(inventory),"providers":inventory,"scan_errors":errors})
 write_json(output/"domain-inventory.json",domain_report);write_json(output/"scan-summary.json",summary)
 write_json(output/"source-scan-findings.json",{"generated_at":stamp,"upstream_commit":commit_sha,"finding_count":len(scan_findings),"findings":scan_findings})
 (output/"README.md").write_text("# Latest automated research snapshot\n\n"+f"- Generated: {stamp}\n- Upstream commit: {commit_sha}\n"+
  f"- Providers scanned: {len(inventory)}/{len(providers)}\n- Literal hostnames: {len(domain_refs)}\n- Fetch errors: {len(errors)}\n\n"+
  "Provider code was downloaded as text only. It was not executed; no provider endpoints were probed. See the JSON reports for evidence and limitations.\n",encoding="utf-8")
 if errors:raise SystemExit(f"Snapshot incomplete: {len(errors)} provider fetch errors; reports were still written.")
 print(json.dumps({"upstream_commit":commit_sha,"providers":len(inventory),"domains":len(domain_refs),"rules":rule_summary},indent=2))
if __name__=="__main__":main()
