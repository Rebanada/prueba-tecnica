#!/usr/bin/env python3
"""Extractor ligero de texto PDF sin dependencias externas.

No sustituye a un extractor PDF completo: sirve para localizar páginas y
comprobar texto visible en pliegos que usan streams Flate y operadores Tj/TJ.
"""
from __future__ import annotations

import re
import sys
import zlib
from pathlib import Path


OBJ_RE = re.compile(rb"(\d+)\s+0\s+obj\s*(.*?)endobj", re.S)
PAGE_RE = re.compile(rb"/Type\s*/Page\b")
CONTENTS_RE = re.compile(rb"/Contents\s+(\d+)\s+0\s+R")


def unescape_pdf_string(raw: bytes) -> str:
    out = bytearray()
    i = 0
    while i < len(raw):
        if raw[i] != 92:
            out.append(raw[i]); i += 1; continue
        i += 1
        if i >= len(raw): break
        c = raw[i]; i += 1
        table = {ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("b"): 8, ord("f"): 12}
        if c in table: out.append(table[c])
        elif c in (40, 41, 92): out.append(c)
        elif 48 <= c <= 55:
            octal = bytes([c])
            for _ in range(2):
                if i < len(raw) and 48 <= raw[i] <= 55: octal += bytes([raw[i]]); i += 1
            out.append(int(octal, 8))
        else: out.append(c)
    return out.decode("cp1252", errors="replace")


def stream_bytes(obj: bytes) -> bytes:
    m = re.search(rb"stream\r?\n(.*?)\r?\nendstream", obj, re.S)
    if not m: return b""
    raw = m.group(1)
    if b"/FlateDecode" in obj:
        try: return zlib.decompress(raw)
        except zlib.error: return b""
    return raw


def extract(path: Path) -> list[str]:
    data = path.read_bytes()
    objects = {int(m.group(1)): m.group(2) for m in OBJ_RE.finditer(data)}
    pages = []
    for num, obj in objects.items():
        if PAGE_RE.search(obj):
            cm = CONTENTS_RE.search(obj)
            content = stream_bytes(objects.get(int(cm.group(1)), b"")) if cm else b""
            strings = []
            for sm in re.finditer(rb"\(((?:\\.|[^\\)])*)\)\s*Tj", content, re.S):
                strings.append(unescape_pdf_string(sm.group(1)))
            for arr in re.findall(rb"\[(.*?)\]\s*TJ", content, re.S):
                for sm in re.finditer(rb"\(((?:\\.|[^\\)])*)\)", arr, re.S):
                    strings.append(unescape_pdf_string(sm.group(1)))
            pages.append((num, " ".join(s.strip() for s in strings if s.strip())))
    # Object numbers are usually page-order for these government PDFs; callers
    # should treat the output as a diagnostic, not as a full layout renderer.
    pages.sort(key=lambda x: x[0])
    return [text for _, text in pages]


def main() -> int:
    if len(sys.argv) != 2:
        print("Uso: extract_pdf_text.py archivo.pdf", file=sys.stderr); return 2
    pages = extract(Path(sys.argv[1]))
    for i, text in enumerate(pages, 1):
        print(f"\n--- PAGE {i} ---\n{text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
