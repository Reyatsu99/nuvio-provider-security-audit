#!/usr/bin/env python3
"""Flag source reviewability indicators; does not deobfuscate or execute."""
import argparse,json,re
from pathlib import Path
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('root',type=Path); ap.add_argument('--out',type=Path); a=ap.parse_args(); results=[]
 for p in sorted(x for x in a.root.rglob('*') if x.is_file() and x.suffix.lower() in {'.js','.mjs','.cjs'}):
  try: data=p.read_text(encoding='utf-8',errors='replace')
  except OSError: continue
  lines=data.splitlines(); one_line=len(lines)<=2 and len(data)>4000; generated=len(re.findall(r'\b_0x[0-9a-fA-F]+\b',data)); decoder=bool(re.search(r'\b(?:atob|fromCharCode)\s*\(',data) and re.search(r'\[\s*\d+\s*\]',data))
  if one_line or generated>=10 or decoder: results.append({'file':str(p.relative_to(a.root)),'bytes':len(data.encode()),'lines':len(lines),'single_or_two_line_large':one_line,'generated_identifier_hits':generated,'string_decoder_pattern':decoder,'note':'Reviewability signal only; minification and bundling can be benign.'})
 result={'flagged_file_count':len(results),'files':results}; out=json.dumps(result,indent=2)
 if a.out: a.out.write_text(out+'\n',encoding='utf-8')
 else: print(out)
if __name__=='__main__': main()
