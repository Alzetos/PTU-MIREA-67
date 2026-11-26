from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from PIL import Image

root = Path(__file__).resolve().parent.parent
out = Path(__file__).resolve().parent / "kompas_inspection"
out.mkdir(exist_ok=True)

for src in sorted(list(root.glob("*.m3d")) + list(root.glob("*.a3d"))):
    print(f"\n## {src.name} ({src.stat().st_size} bytes)")
    try:
        with ZipFile(src) as zf:
            print("parts:", ", ".join(zf.namelist()))
            for part in ("FileInfo", "Sources", "MetaInfo", "MetaProductInfo"):
                if part not in zf.namelist():
                    continue
                data = zf.read(part)
                for enc in ("utf-16", "utf-8", "cp1251"):
                    try:
                        text = data.decode(enc)
                        if any(c.isalpha() for c in text):
                            (out / f"{src.stem}_{part}.txt").write_text(text, encoding="utf-8")
                            if part in ("FileInfo", "Sources", "MetaInfo"):
                                print(f"{part}: {text[:1200]!r}")
                            break
                    except UnicodeError:
                        pass
            if "Preview" in zf.namelist():
                raw = zf.read("Preview")
                pos = raw.find(b"II*")
                if pos >= 0:
                    im = Image.open(BytesIO(raw[pos:]))
                    target = out / f"{src.stem}_preview.png"
                    im.save(target)
                    print("preview:", im.size, target)
    except Exception as exc:
        print("ERROR", type(exc).__name__, str(exc))
