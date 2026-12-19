#!/usr/bin/env python3
"""Extract literal HTTP(S) hostnames from source text; no network access."""
import argparse,json,re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit
URL=re.compile(r"https?://[^\s\"'<>]+")
EXTS={'.js','.mjs','.cjs','.ts','.json'}
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('root',type=Path); ap.add_argument('--out',type=Path); a=ap.parse_args(); hosts=defaultdict(list)
 for p in sorted(x for x in a.root.rglob('*') if x.is_file() and x.suffix.lower() in EXTS):
  try: lines=p.read_text(encoding='utf-8',errors='replace').splitlines()
  except OSError: continue
  for n,line in enumerate(lines,1):
   for u in URL.findall(line):
    try: host=(urlsplit(u.rstrip('),;')).hostname or '').lower()
    except ValueError: continue
    if host: hosts[host].append({'file':str(p.relative_to(a.root)),'line':n})
 result={'domain_count':len(hosts),'domains':[{'host':h,'references':v} for h,v in sorted(hosts.items())]}; out=json.dumps(result,indent=2)
 if a.out: a.out.write_text(out+'\n',encoding='utf-8')
 else: print(out)
if __name__=='__main__': main()
