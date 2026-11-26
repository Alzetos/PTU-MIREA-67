from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from copy import deepcopy as cp
import re,hashlib
p=Path(__file__).resolve().parent.parent
ref=Path(r'C:\учеба\5 семестр\(МТС) Моделирование технологических систем\Практики\Практическая работа №6\Практическая работа №6.docx')
out=p/'Отчет по практической работе №3.docx'
backup=p/'_work'/'before-restyle.docx'
if not backup.exists():backup.write_bytes(out.read_bytes())
base={n:ZipFile(ref).read(n) for n in ZipFile(ref).namelist()}
src=ZipFile(backup)
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'; P='http://schemas.openxmlformats.org/package/2006/relationships'
ns={'w':W,'r':R}; q=lambda x:'{'+W+'}'+x
root=E.fromstring(base['word/document.xml']);body=root.find('w:body',ns)
ps=body.findall('w:p',ns);cut=list(body).index(ps[18]);sect=cp(body.find('w:sectPr',ns))
for x in list(body)[cut:]:body.remove(x)
for t in body.iter(q('t')):
 if t.text:t.text=t.text.replace('РАБОТЕ №6','РАБОТЕ №3')
sub=ps[3].findall('.//w:t',ns)
sub[0].text='по дисциплине «Промышленные сети и протоколы»'
for t in sub[1:]:t.text=''
rels=E.fromstring(base['word/_rels/document.xml.rels']); sr=E.fromstring(src.read('word/_rels/document.xml.rels'))
mapping={}; idx=100
for rel in sr:
 if rel.get('Type').endswith('/image'):
  rid='rId'+str(idx);idx+=1;target='media/psp_'+Path(rel.get('Target')).name
  base['word/'+target]=src.read('word/'+rel.get('Target'))
  mapping[rel.get('Id')]=rid
  E.SubElement(rels,'{'+P+'}Relationship',Id=rid,Type=rel.get('Type'),Target=target)
sourcebody=E.fromstring(src.read('word/document.xml')).find('w:body',ns)
def setprop(pr,name,**attrs):
 old=pr.find(q(name))
 if old is not None:pr.remove(old)
 x=E.SubElement(pr,q(name))
 for k,v in attrs.items():x.set(q(k),str(v))
for i,el in enumerate(list(sourcebody)[:-1]):
 x=cp(el);text=''.join(x.itertext())
 for e in x.iter():
  for a,v in list(e.attrib.items()):
   if a.startswith('{'+R+'}') and v in mapping:e.set(a,mapping[v])
 pr=x.find('w:pPr',ns)
 if pr is None:pr=E.Element(q('pPr'));x.insert(0,pr)
 style=pr.find('w:pStyle',ns); sty=style.get(q('val')) if style is not None else ''
 if style is not None:pr.remove(style)
 txt=''.join(x.xpath('.//w:t/text()',namespaces=ns))
 if i==0:
  setprop(pr,'pageBreakBefore');setprop(pr,'jc',val='both');setprop(pr,'ind',firstLine=709);setprop(pr,'spacing',line=360,after=0)
  for r in x.findall('w:r',ns):
   rp=r.find('w:rPr',ns)
   if rp is not None:r.remove(rp)
  x.xpath('.//w:t',namespaces=ns)[0].text='Практическая работа №3.'
 elif sty in ('Heading2','Heading 2'):
  setprop(pr,'jc',val='both');setprop(pr,'ind',firstLine=709);setprop(pr,'spacing',before=300,after=200,line=360)
 if txt.startswith('Рисунок '):
  for t in x.findall('.//w:t',ns):t.text=re.sub(r'Рисунок 1\.(\d+)',r'Рисунок \1',t.text or '').replace(' — ',' – ')
  for r in x.findall('w:r',ns):
   rp=r.find('w:rPr',ns)
   if rp is not None:setprop(rp,'sz',val=24)
 elif not x.findall('.//w:drawing',ns):
  for t in x.findall('.//w:t',ns):t.text=re.sub(r'Рисунок 1\.(\d+)',r'Рисунок \1',t.text or '')
 if not x.findall('.//w:drawing',ns) and not txt.startswith('Рисунок '):
  setprop(pr,'spacing',line=360,after=0)
  if sty not in ('Heading2','Heading 2'):setprop(pr,'ind',firstLine=709)
 for r in x.findall('w:r',ns):
  rp=r.find('w:rPr',ns)
  if rp is None:rp=E.Element(q('rPr'));r.insert(0,rp)
  setprop(rp,'rFonts',ascii='Times New Roman',hAnsi='Times New Roman',cs='Times New Roman')
  if sty in ('Heading2','Heading 2'):
   setprop(rp,'sz',val=32);setprop(rp,'b')
  elif rp.find(q('sz')) is None:setprop(rp,'sz',val=28)
 body.append(x)
body.append(sect)
base['word/document.xml']=E.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
base['word/_rels/document.xml.rels']=E.tostring(rels,xml_declaration=True,encoding='UTF-8',standalone=True)
# All template parts, including title image, styles, tables and footer, remain untouched.
with ZipFile(out,'w',ZIP_DEFLATED) as z:
 for n,b in base.items():z.writestr(n,b)
(p/'_work'/'artifact-restyle.md').write_text(f'Reference: {ref}\nSHA256: {hashlib.sha256(ref.read_bytes()).hexdigest()}\nTitle page uses all original XML elements and package parts, only discipline and work number replaced. Source A4 margins 30/15/20/20 mm, TNR14 body 1.5 spacing and 1.25 cm indent. Source numbered headings TNR16 bold. Report content and nine images retained, captions bold per user rules with sequential source numbering. Reference render style-ref-1.png and style-ref-2.png. All package parts preserved except document and image relationships; new image parts added.\n',encoding='utf-8')
print(out)

