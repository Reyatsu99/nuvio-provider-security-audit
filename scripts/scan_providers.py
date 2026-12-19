#!/usr/bin/env python3
"""Heuristic source scanner. Reads text; never executes provider code."""
import argparse, json, re
from pathlib import Path

RULES = [
 ("dynamic-execution", "high", r"\b(?:eval|Function)\s*\(", "Trace dynamic code execution inputs."),
 ("browser-storage", "medium", r"\b(?:localStorage|sessionStorage|document\.cookie)\b", "Determine what data is stored or read."),
 ("credential-like", "medium", r"(?i)(?:api[_-]?key|access[_-]?token|bearer\s+)[\s:=\"']{0,8}[A-Za-z0-9_./+=-]{12,}", "Validate whether the literal is public or secret."),
 ("html-sink", "medium", r"\.innerHTML\s*=", "Trace assigned content for injection risk."),
 ("blocking-wait", "high", r"\bAtomics\.wait\s*\(", "Potential synchronous blocking wait."),
 ("remote-config", "medium", r"https?://(?:raw\.githubusercontent\.com|github\.com)/[^\s\"']+", "Review remote configuration pinning and integrity."),
 ("legacy-hash", "low", r"(?i)\b(?:md5|sha1)\b", "Determine whether used for security or compatibility."),
]
EXTS={'.js','.mjs','.cjs','.ts','.json'}
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('root',type=Path); ap.add_argument('--json-out',type=Path); ap.add_argument('--markdown-out',type=Path); a=ap.parse_args(); findings=[]
 for p in sorted(x for x in a.root.rglob('*') if x.is_file() and x.suffix.lower() in EXTS):
  try: lines=p.read_text(encoding='utf-8',errors='replace').splitlines()
  except OSError: continue
  for n,line in enumerate(lines,1):
   for rule,sev,pat,note in RULES:
    if re.search(pat,line): findings.append({'file':str(p.relative_to(a.root)),'line':n,'rule':rule,'severity_hint':sev,'evidence':line.strip()[:500],'review_note':note})
 report={'root':str(a.root),'finding_count':len(findings),'disclaimer':'Heuristic leads only; not vulnerability or malware verdicts.','findings':findings}; rendered=json.dumps(report,indent=2)
 if a.json_out: a.json_out.write_text(rendered+'\n',encoding='utf-8')
 else: print(rendered)
 if a.markdown_out:
  rows=['# Static scan results','','Heuristic leads only; not vulnerability or malware verdicts.','','| File | Line | Rule | Hint |','|---|---:|---|---|']+[f"| {x['file']} | {x['line']} | {x['rule']} | {x['severity_hint']} |" for x in findings]; a.markdown_out.write_text('\n'.join(rows)+'\n',encoding='utf-8')
if __name__=='__main__': main()
