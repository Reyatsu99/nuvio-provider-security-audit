#!/usr/bin/env python3
"""Conservative static JavaScript string-table resolver. Never executes JavaScript."""
from __future__ import annotations
import argparse
import ast
import base64
import json
import re
from pathlib import Path
from urllib.parse import urlparse

IDENT = r"[A-Za-z_$][\w$]*"
NUMBER = r"(?:0x[0-9a-fA-F]+|0b[01]+|0o[0-7]+|\d+)"
CALL_EXPR = r"[A-Za-z0-9_$+\-*/%() \t]+"

def read_string(src: str, pos: int):
    quote, out, i = src[pos], [], pos + 1
    while i < len(src):
        ch = src[i]
        if ch == quote:
            return "".join(out), i + 1
        if ch == "\\" and i + 1 < len(src):
            nxt = src[i + 1]
            simple = {"n":"\n","r":"\r","t":"\t","b":"\b","f":"\f","v":"\v","0":"\0","\\":"\\","'":"'","\"":"\""}
            if nxt == "x" and i + 3 < len(src):
                try: out.append(chr(int(src[i+2:i+4], 16))); i += 4; continue
                except ValueError: pass
            if nxt == "u" and i + 5 < len(src):
                try: out.append(chr(int(src[i+2:i+6], 16))); i += 6; continue
                except ValueError: pass
            out.append(simple.get(nxt, nxt)); i += 2; continue
        out.append(ch); i += 1
    return None, pos

def extract_array(src: str, name: str):
    patterns = [
        rf"\b(?:var|let|const)\s+{re.escape(name)}\s*=\s*function\s*\([^)]*\)\s*\{{\s*return\s*\[",
        rf"\bfunction\s+{re.escape(name)}\s*\([^)]*\)\s*\{{\s*return\s*\[",
        rf"\bfunction\s+{re.escape(name)}\s*\([^)]*\)\s*\{{\s*(?:var|let|const)\s+{IDENT}\s*=\s*\[",
        rf"\b{re.escape(name)}\s*=\s*\(\s*\)\s*=>\s*\[",
    ]
    match = next((m for p in patterns if (m := re.search(p, src))), None)
    if not match: return None
    i, values = match.end(), []
    while i < len(src):
        while i < len(src) and (src[i].isspace() or src[i] == ","): i += 1
        if i >= len(src): return None
        if src[i] == "]": return values
        if src[i] in ("'", '"', chr(96)):
            value, end = read_string(src, i)
            if value is None: return None
            values.append(value); i = end; continue
        return None
    return None

def safe_number(expr: str, object_maps=None):
    """Evaluate only integer literals and arithmetic AST nodes; no names or calls."""
    expr = expr.strip().replace("!==", "!=").replace("===", "==")
    if not re.fullmatch(r"[A-Za-z0-9_$\.xXbBoO_()+\-*/% \t]+", expr): return None
    expr = re.sub(r"(?<![\w])0x[0-9a-fA-F_]+", lambda m: str(int(m.group(0).replace("_",""),16)), expr)
    expr = re.sub(r"(?<![\w])0b[01_]+", lambda m: str(int(m.group(0).replace("_",""),2)), expr)
    expr = re.sub(r"(?<![\w])0o[0-7_]+", lambda m: str(int(m.group(0).replace("_",""),8)), expr)
    try: tree = ast.parse(expr, mode="eval")
    except SyntaxError: return None
    object_maps = object_maps or {}
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name): return object_maps.get(n.value.id, {}).get(n.attr)
        if isinstance(n, ast.Constant) and type(n.value) is int: return n.value
        if isinstance(n, ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            v=ev(n.operand); return v if isinstance(n.op,ast.UAdd) else -v
        if isinstance(n, ast.BinOp) and isinstance(n.op,(ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,ast.Mod)):
            a,b=ev(n.left),ev(n.right)
            if a is None or b is None or (isinstance(n.op,(ast.Div,ast.FloorDiv,ast.Mod)) and b==0): return None
            if isinstance(n.op,ast.Add): return a+b
            if isinstance(n.op,ast.Sub): return a-b
            if isinstance(n.op,ast.Mult): return a*b
            if isinstance(n.op,ast.Div): return a//b if a % b == 0 else None
            if isinstance(n.op,ast.FloorDiv): return a//b
            return a%b
        return None
    value=ev(tree)
    return value if isinstance(value,int) and abs(value) <= 10**9 else None

def find_decoder(src: str):
    for m in re.finditer(rf"\bfunction\s+({IDENT})\s*\(\s*({IDENT})(?:\s*,[^)]*)?\)\s*\{{", src):
        name,arg=m.group(1),m.group(2); body=src[m.end():m.end()+2200]
        off=re.search(rf"\b{re.escape(arg)}\s*=\s*{re.escape(arg)}\s*-\s*({NUMBER})",body)
        lookup=re.search(rf"\b({IDENT})\s*\(\s*\)\s*\[\s*{re.escape(arg)}\s*\]",body)
        if off and lookup: return {"decoder":name,"table":lookup.group(1),"offset":int(off.group(1),0)}
        local_lookup=re.search(rf"\b(?:var|let|const)\s+({IDENT})\s*=\s*({IDENT})\s*\(\s*\)\s*;.*?\b\1\s*\[\s*{re.escape(arg)}\s*\]",body,re.S)
        if off and local_lookup: return {"decoder":name,"table":local_lookup.group(2),"offset":int(off.group(1),0)}
    return None

def find_rotation_count(src: str, table_name: str):
    """Recognize only a literal-bounded for-loop that repeatedly shifts the table."""
    t=re.escape(table_name)
    call=rf"{t}\s*\(\s*\)"
    rotate_patterns=[
        rf"for\s*\(\s*(?:var|let)\s+{IDENT}\s*=\s*0\s*;\s*{IDENT}\s*<\s*({NUMBER})\s*;\s*{IDENT}\s*(?:\+\+|\+=\s*1)\s*\)\s*\{{\s*{call}\s*\.\s*push\s*\(\s*{call}\s*\.\s*shift\s*\(\s*\)\s*\)\s*;?\s*\}}",
        rf"for\s*\(\s*(?:var|let)\s+{IDENT}\s*=\s*0\s*;\s*{IDENT}\s*<\s*({NUMBER})\s*;\s*{IDENT}\s*(?:\+\+|\+=\s*1)\s*\)\s*\{{\s*{call}\s*\[\s*['\"]push['\"]\s*\]\s*\(\s*{call}\s*\[\s*['\"]shift['\"]\s*\]\s*\(\s*\)\s*\)\s*;?\s*\}}",
    ]
    for p in rotate_patterns:
        m=re.search(p,src)
        if m: return int(m.group(1),0), "literal-bounded for-loop"
    return 0, "no supported static rotation loop"

def _numeric_object_maps(src: str):
    maps = {}
    for m in re.finditer(rf"\b(?:var|let|const)\s+({IDENT})\s*=\s*\{{([^{{}}]*)\}}", src):
        values = {}
        for key, value in re.findall(rf"({IDENT})\s*:\s*({NUMBER})", m.group(2)):
            values[key] = int(value, 0)
        if values:
            maps[m.group(1)] = values
    return maps

def _decode_obfuscated_value(value: str, encoded: bool):
    if not encoded:
        return value
    # The common obfuscator uses a nonstandard alphabet: lowercase, uppercase, digits, +, /.
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+/="
    output = bytearray()
    accumulator = 0
    bits = 0
    try:
        for char in value:
            if char == "=":
                break
            digit = alphabet.find(char)
            if digit < 0:
                continue
            accumulator = (accumulator << 6) | digit
            bits += 6
            if bits >= 8:
                bits -= 8
                output.append((accumulator >> bits) & 0xff)
        return bytes(output).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return None

def _js_parse_int(value):
    match = re.match(r"^\s*([+-]?(?:0[xX][0-9a-fA-F]+|\d+))", str(value))
    if not match:
        return None
    token = match.group(1)
    try:
        sign = -1 if token.startswith("-") else 1
        clean = token.lstrip("+-")
        return sign * int(clean, 16 if clean.lower().startswith("0x") else 10)
    except ValueError:
        return None

def _eval_checksum(node, decoder_names, offset, table, object_maps):
    if isinstance(node, ast.Expression):
        return _eval_checksum(node.body, decoder_names, offset, table, object_maps)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v = _eval_checksum(node.operand, decoder_names, offset, table, object_maps)
        if v is None: return None
        return v if isinstance(node.op, ast.UAdd) else -v
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod)):
        a = _eval_checksum(node.left, decoder_names, offset, table, object_maps)
        b = _eval_checksum(node.right, decoder_names, offset, table, object_maps)
        if a is None or b is None or (isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and b == 0): return None
        if isinstance(node.op, ast.Add): return a + b
        if isinstance(node.op, ast.Sub): return a - b
        if isinstance(node.op, ast.Mult): return a * b
        if isinstance(node.op, ast.Div): return a / b
        if isinstance(node.op, ast.FloorDiv): return a // b
        return a % b
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "parseInt" and len(node.args) == 1:
        inner = node.args[0]
        if not (isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name) and inner.func.id in decoder_names and len(inner.args) == 1):
            return None
        arg = inner.args[0]
        if isinstance(arg, ast.Constant) and type(arg.value) is int:
            raw = arg.value
        elif isinstance(arg, ast.Attribute) and isinstance(arg.value, ast.Name):
            raw = object_maps.get(arg.value.id, {}).get(arg.attr)
        else:
            raw = None
        if raw is None: return None
        index = raw - offset
        if not 0 <= index < len(table): return None
        return _js_parse_int(table[index])
    return None

def find_checksum_rotation(src: str, table_name: str, decoder: str, offset: int, raw_table: list[str]):
    """Solve a common obfuscator IIFE checksum by testing rotations, without running JS."""
    t = re.escape(table_name)
    iife = re.search(
        rf"\(\s*function\s*\(\s*({IDENT})\s*,\s*({IDENT})\s*\)\s*\{{(?P<body>.*?)\}}\s*\(\s*{t}\s*,\s*({NUMBER})\s*\)\s*\)",
        src, re.S
    )
    if not iife or not raw_table:
        return None
    body = iife.group("body")
    assignment = re.search(
        rf"\b(?:var|let|const)\s+({IDENT})\s*=\s*(.*?);\s*if\s*\(\s*\1\s*===\s*{re.escape(iife.group(2))}\s*\)",
        body, re.S
    )
    if not assignment:
        return None
    expression = assignment.group(2).strip()
    # This recognizer is limited to parseInt(decoder(number-or-local-numeric-property)) arithmetic.
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError:
        return None
    target = int(iife.group(4), 0)
    object_maps = _numeric_object_maps(body)
    decoder_names = {decoder}
    decoder_names.update(m.group(1) for m in re.finditer(rf"\b({IDENT})\s*=\s*{re.escape(decoder)}\b", body))
    encoded = "decodeURIComponent" in src and "fromCharCode" in src and "charAt" in src and "indexOf" in src
    for rotations in range(len(raw_table)):
        rotated = raw_table[rotations:] + raw_table[:rotations]
        decoded = [(_decode_obfuscated_value(x, encoded) if encoded else x) or x for x in rotated]
        value = _eval_checksum(tree, decoder_names, offset, decoded, object_maps)
        if value is not None and abs(value - target) < 1e-9:
            return rotations, "checksum-verified static rotation", encoded
    return None

def decode_source(src: str):
    dec=find_decoder(src)
    if not dec:
        return {"status":"unsupported","reason":"No supported named decoder with constant subtraction was found.","decoded_call_count":0,"strings":[]}
    table=extract_array(src,dec["table"])
    if table is None:
        return {"status":"unsupported","reason":"Decoder found, but its table is not a direct literal array.","decoder":dec,"decoded_call_count":0,"strings":[]}
    rotations, rotation_method=find_rotation_count(src,dec["table"])
    checksum = find_checksum_rotation(src, dec["table"], dec["decoder"], dec["offset"], table)
    encoded_table = False
    if checksum is not None:
        rotations, rotation_method, encoded_table = checksum
    if table: rotations %= len(table)
    rotated=table[rotations:]+table[:rotations] if table else table
    decoded_table = [(_decode_obfuscated_value(x, encoded_table) if encoded_table else x) or x for x in rotated]
    calls=[]
    object_maps=_numeric_object_maps(src)
    decoder_names = {dec["decoder"]}
    decoder_names.update(m.group(1) for m in re.finditer(rf"\b({IDENT})\s*=\s*{re.escape(dec['decoder'])}\b", src))
    decoder_pattern = "|".join(re.escape(name) for name in sorted(decoder_names))
    pattern=re.compile(rf"\b(?:{decoder_pattern})\s*\(\s*([^()]*(?:\([^()]*\)[^()]*)?)\s*\)")
    for m in pattern.finditer(src):
        raw=safe_number(m.group(1), object_maps)
        if raw is None: continue
        idx=raw-dec["offset"]
        if 0 <= idx < len(rotated):
            value=decoded_table[idx]
            calls.append({"argument":m.group(1).strip(),"raw_argument":raw,"index":idx,"value":value,"source_offset":m.start()})
    urls=[]
    seen=set()
    for item in calls:
        value=item["value"]
        if re.match(r"^https?://",value,re.I):
            host=(urlparse(value).hostname or "").lower()
            valid_host = bool(host and re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", host))
            if valid_host and host not in seen:
                seen.add(host); urls.append({"host":host,"example":value,"source_offset":item["source_offset"]})
    return {"status":"partial" if calls else "table_extracted_no_calls","decoder":dec,"decoder_aliases":sorted(decoder_names),
            "table_length":len(table),"rotation_count":rotations,"rotation_method":rotation_method,
            "rotation_applied":bool(rotations),"rotation_verified":rotation_method == "checksum-verified static rotation",
            "table_base64_decoded":encoded_table,"decoded_call_count":len(calls),"strings":calls,
            "decoded_url_hosts":urls,
            "unresolved":"Only recognized literal-bounded or checksum-verified rotations and safe numeric expressions are resolved. Check reachability and surrounding control flow manually."}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path); ap.add_argument("--out",type=Path); a=ap.parse_args()
    paths=[a.source] if a.source.is_file() else sorted(p for p in a.source.rglob("*") if p.is_file() and p.suffix.lower() in {".js",".mjs",".cjs"})
    results=[]
    for p in paths:
        try: src=p.read_text(encoding="utf-8",errors="replace")
        except OSError as e: results.append({"file":str(p),"status":"read_error","reason":str(e)}); continue
        item=decode_source(src); item["file"]=str(p); results.append(item)
    report={"tool":"static-string-table-triage","version":2,"execution":"none","files_examined":len(results),
            "supported_files":sum(x.get("status") in {"partial","table_extracted_no_calls"} for x in results),"files":results}
    output=json.dumps(report,indent=2,ensure_ascii=False)+"\n"
    if a.out: a.out.write_text(output,encoding="utf-8")
    else: print(output)

if __name__=="__main__": main()
