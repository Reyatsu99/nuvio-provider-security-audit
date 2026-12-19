#!/usr/bin/env python3
"""Conservative static extraction of JavaScript string-table mappings; never executes JS."""
import argparse
import json
import re
from pathlib import Path

IDENT = r"[A-Za-z_$][\w$]*"
NUMBER = r"(?:0x[0-9a-fA-F]+|\d+)"


def read_string(src, pos):
    quote, out, i = src[pos], [], pos + 1
    while i < len(src):
        ch = src[i]
        if ch == quote:
            return "".join(out), i + 1
        if ch == "\\" and i + 1 < len(src):
            nxt = src[i + 1]
            simple = {"n":"\n","r":"\r","t":"\t","b":"\b","f":"\f","v":"\v",
                      "0":"\0","\\":"\\","'":"'","\"":"\""}
            if nxt == "x" and i + 3 < len(src):
                try:
                    out.append(chr(int(src[i+2:i+4], 16))); i += 4; continue
                except ValueError: pass
            if nxt == "u" and i + 5 < len(src):
                try:
                    out.append(chr(int(src[i+2:i+6], 16))); i += 6; continue
                except ValueError: pass
            out.append(simple.get(nxt, nxt)); i += 2; continue
        out.append(ch); i += 1
    return None, pos


def extract_array(src, name):
    patterns = [
        rf"\b(?:var|let|const)\s+{re.escape(name)}\s*=\s*function\s*\([^)]*\)\s*\{{\s*return\s*\[",
        rf"\bfunction\s+{re.escape(name)}\s*\([^)]*\)\s*\{{\s*return\s*\[",
        rf"\b{re.escape(name)}\s*=\s*\(\s*\)\s*=>\s*\[",
    ]
    match = next((m for p in patterns if (m := re.search(p, src))), None)
    if not match:
        return None
    i, values = match.end(), []
    while i < len(src):
        while i < len(src) and (src[i].isspace() or src[i] == ","):
            i += 1
        if i >= len(src): return None
        if src[i] == "]": return values
        if src[i] in ("'", '"', chr(96)):
            value, end = read_string(src, i)
            if value is None: return None
            values.append(value); i = end; continue
        return None
    return None


def find_decoder(src):
    for m in re.finditer(rf"\bfunction\s+({IDENT})\s*\(\s*({IDENT})\s*\)\s*\{{", src):
        name, arg = m.group(1), m.group(2)
        body = src[m.end():m.end()+1800]
        off = re.search(rf"\b{re.escape(arg)}\s*=\s*{re.escape(arg)}\s*-\s*({NUMBER})", body)
        lookup = re.search(rf"\b({IDENT})\s*\(\s*\)\s*\[\s*{re.escape(arg)}\s*\]", body)
        if off and lookup:
            return {"decoder": name, "table": lookup.group(1), "offset": int(off.group(1), 0)}
    return None


def decode_source(src):
    dec = find_decoder(src)
    if not dec:
        return {"status":"unsupported","reason":"No supported simple decoder pattern found.","decoded_call_count":0,"strings":[]}
    table = extract_array(src, dec["table"])
    if table is None:
        return {"status":"unsupported","reason":"Decoder found, but table is not a direct literal array.","decoder":dec,"decoded_call_count":0,"strings":[]}
    calls, pattern = [], re.compile(rf"\b{re.escape(dec['decoder'])}\s*\(\s*({NUMBER})\s*\)")
    for m in pattern.finditer(src):
        raw = int(m.group(1), 0); idx = raw - dec["offset"]
        if 0 <= idx < len(table):
            calls.append({"argument":m.group(1),"index":idx,"value":table[idx],"source_offset":m.start()})
    return {"status":"partial" if calls else "table_extracted_no_calls","decoder":dec,
            "table_length":len(table),"decoded_call_count":len(calls),"rotation_applied":False,
            "strings":calls,"unresolved":"Rotation/bootstrap logic and computed arguments are not evaluated."}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path); ap.add_argument("--out",type=Path); a=ap.parse_args()
    paths=[a.source] if a.source.is_file() else sorted(p for p in a.source.rglob("*") if p.is_file() and p.suffix.lower() in {".js",".mjs",".cjs"})
    results=[]
    for p in paths:
        try: src=p.read_text(encoding="utf-8",errors="replace")
        except OSError as e: results.append({"file":str(p),"status":"read_error","reason":str(e)}); continue
        item=decode_source(src); item["file"]=str(p); results.append(item)
    report={"tool":"static-string-table-triage","version":1,"execution":"none","files_examined":len(results),
            "supported_files":sum(x.get("status") in {"partial","table_extracted_no_calls"} for x in results),"files":results}
    output=json.dumps(report,indent=2,ensure_ascii=False)+"\n"
    if a.out: a.out.write_text(output,encoding="utf-8")
    else: print(output)


if __name__=="__main__": main()
