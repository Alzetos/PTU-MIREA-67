from pathlib import Path
import re

root = Path(__file__).resolve().parent
src = root / "m3d_unpacked"
for p in src.iterdir():
    if not p.is_file():
        continue
    data = p.read_bytes()
    ascii_s = [m.decode("ascii", "ignore") for m in re.findall(rb"[\x20-\x7e]{4,}", data)]
    utf16_s = []
    for endian, pattern in [("utf-16le", rb"(?:[\x20-\x7e\x80-\xff]\x00){3,}"),
                            ("utf-16be", rb"(?:\x00[\x20-\x7e\x80-\xff]){3,}")]:
        for m in re.findall(pattern, data):
            try:
                s = m.decode(endian).strip("\x00")
                if s:
                    utf16_s.append(s)
            except UnicodeDecodeError:
                pass
    print(f"\n## {p.name}")
    for s in ascii_s + utf16_s:
        print(s)
