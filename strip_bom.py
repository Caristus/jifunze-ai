from pathlib import Path
base = Path(r"C:\Users\ESTHER M\Documents\jifunze_ai")
BOM = b"\xef\xbb\xbf"
cleaned = []
targets = list((base / "apps").rglob("*.py")) + list((base / "config").rglob("*.py"))
targets += [p for p in base.glob("*.py")]
targets += list((base / "templates").rglob("*.html"))
for p in targets:
    try:
        raw = p.read_bytes()
    except Exception:
        continue
    if BOM in raw:
        p.write_bytes(raw.replace(BOM, b""))
        cleaned.append(str(p.relative_to(base)))
print("BOM stripped from %d file(s):" % len(cleaned))
for c in cleaned:
    print("  -", c)
