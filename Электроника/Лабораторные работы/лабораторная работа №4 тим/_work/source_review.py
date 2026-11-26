from pathlib import Path
from pypdf import PdfReader
from docx import Document
root=Path(__file__).parents[2]
target=Path(__file__).parents[1]
pdf=PdfReader(target/'4 Лабраб Счетчики (3).pdf')
print('PDF PAGES',len(pdf.pages))
for i,p in enumerate(pdf.pages):
 print('\n=== PDF',i+1,'===\n',p.extract_text()[:12000])
for path in [root/'титульник.docx',root/'Лабораторная работа №1'/'Отчет по лабораторной работе №1.docx',root/'Лабораторная работа №2'/'Отчёт по лабораторной работе №2 — готово.docx',root/'Лабораторная работа №3'/'Лабораторная работа №3 (готово).docx']:
 d=Document(path)
 print('\n=== DOC',path.name,'SECTIONS',len(d.sections),'===')
 for p in d.paragraphs:
  if p.text.strip(): print(p.style.name,repr(p.text[:300]))
 print('TABLES',len(d.tables),'IMAGES',len(d.inline_shapes))
 for t in d.tables[:3]:
  for row in t.rows[:5]: print(' | '.join(c.text.replace('\n','; ')[:100] for c in row.cells))
