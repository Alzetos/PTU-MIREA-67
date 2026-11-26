from pathlib import Path
from docx import Document
from zipfile import ZipFile

root = Path(__file__).resolve().parent.parent
source = root / "Задание -1 (1).docx"
out = Path(__file__).resolve().parent

doc = Document(source)
lines = []
for i, p in enumerate(doc.paragraphs, 1):
    text = p.text.strip()
    if text:
        lines.append(f"P{i}: {text}")
for ti, table in enumerate(doc.tables, 1):
    lines.append(f"\nTABLE {ti}")
    for row in table.rows:
        lines.append(" | ".join(cell.text.replace("\n", " / ") for cell in row.cells))
(out / "assignment_text.txt").write_text("\n".join(lines), encoding="utf-8")

media = out / "docx_media"
media.mkdir(exist_ok=True)
with ZipFile(source) as zf:
    for name in zf.namelist():
        if name.startswith("word/media/") and not name.endswith("/"):
            (media / Path(name).name).write_bytes(zf.read(name))

print(f"paragraphs={len(doc.paragraphs)} tables={len(doc.tables)} images={len(list(media.iterdir()))}")

# KOMPAS Preview container stores a JPEG payload after a short proprietary header.
preview = out / "m3d_unpacked" / "Preview"
if preview.exists():
    raw = preview.read_bytes()
    start = raw.find(b"II*")
    if start >= 0:
        from io import BytesIO
        from PIL import Image
        Image.open(BytesIO(raw[start:])).save(out / "m3d_preview.png")
