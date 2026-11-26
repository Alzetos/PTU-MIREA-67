from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import hashlib,json,zipfile
p=Path(__file__).resolve().parent.parent
ref=p/'Пр3.Задание (2).docx'
d=Document(ref)
inventory={x:hashlib.sha256(zipfile.ZipFile(ref).read(x)).hexdigest() for x in zipfile.ZipFile(ref).namelist()}
(p/'_work'/'inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
(p/'_work'/'artifact.md').write_text(f'''Reference: {ref}
SHA256: {hashlib.sha256(ref.read_bytes()).hexdigest()}
Reference render: reference.png, one page, one section. No tables, headers, images or controls.
Source title centered bold Times New Roman 14; task label italic 14; task list 14.
A4 portrait; source margins 30/15/20/20 mm. User formatting rules override right margin to 10 mm and body line spacing to 1.5.
Slots: document.xml/body/p[1] preserve title; p[2:8] retain task content, normalize formatting and extend with purpose and execution sections. No title page supplied.
Preserve all existing styles, numbering and package parts; python-docx required for image insertion. Baseline package hashes in inventory.json.
New body: purpose, four original tasks, numbered execution subsections, nine figures, conclusion. Figure names exactly match file stems, 12 pt bold centered single line spacing, 6 mm after. Body TNR 14 justified 1.25 cm first indent. Heading 2 16 pt, 1.25 cm left. New footer PAGE centered. Reference remains unchanged.
''',encoding='utf-8')
# Retain the reference package and title component, replace task flow with expanded report.
for x in list(d.element.body)[:-1]: d.element.body.remove(x)
s=d.sections[0]; s.left_margin=Cm(3);s.right_margin=Cm(1);s.top_margin=s.bottom_margin=Cm(2)
normal=d.styles['Normal']; normal.font.name='Times New Roman';normal.font.size=Pt(14)
normal.font.color.rgb=RGBColor(0,0,0)
pf=normal.paragraph_format;pf.line_spacing=1.5;pf.first_line_indent=Cm(1.25);pf.space_after=pf.space_before=Pt(0);pf.widow_control=True
for name,size in [('Title',14),('Heading 2',16)]:
 st=d.styles[name] if name in d.styles else d.styles.add_style(name,1);st.font.name='Times New Roman';st.font.size=Pt(size);st.font.bold=True;st.font.color.rgb=RGBColor(0,0,0)
 st.paragraph_format.first_line_indent=Cm(0);st.paragraph_format.keep_with_next=True
 st.paragraph_format.line_spacing=1.5
 if name=='Heading 2':
  st.paragraph_format.left_indent=Cm(1.25);st.paragraph_format.space_before=Pt(15);st.paragraph_format.space_after=Pt(10)
def para(t):
 x=d.add_paragraph(t);x.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY;return x
def heading(t,new=False):
 x=d.add_paragraph(t,'Heading 2');x.paragraph_format.page_break_before=new;return x
def fig(stem,n,width=12):
 x=d.add_paragraph();x.alignment=1;f=x.paragraph_format;f.first_line_indent=Cm(0);f.line_spacing=1;f.keep_with_next=True
 x.add_run().add_picture(str(p/'Скриншоты'/f'{stem}.png'),width=Cm(width))
 x=d.add_paragraph(f'Рисунок 1.{n} — {stem}');x.alignment=1;f=x.paragraph_format;f.first_line_indent=Cm(0);f.line_spacing=1;f.space_after=Cm(.6);f.keep_together=True
 for r in x.runs:r.bold=True;r.font.size=Pt(12)
x=d.add_paragraph('Практическая работа №3','Title');x.alignment=1
para('Цель работы — настроить эмуляцию устройств и температурных тегов, задать поведение тегов и подготовить их чтение в Owen OPC Server по протоколу Modbus RTU.')
x=para('Задание');x.runs[0].italic=True
for t in ['Эмулировать устройства.','Эмулировать теги.','Эмулировать поведение тегов температур.','Читать теги температур в Owen OPC Server.']:para('— '+t)
heading('1 Выполнение работы')
para('Создан проект с устройствами ТРМ148, ДХт-RS и ТРМ200 (Рисунок 1.1). В Owen OPC Server выбран протокол Modbus RTU, порт COM4, скорость 9600 бит/с, 8 бит данных, без проверки чётности и один стоповый бит. В эмуляторе используется порт COM7.')
fig('Конфигурация проекта',1,15)
heading('1.1 Эмуляция датчика температуры',True)
para('Для датчика ДХт-RS с адресом устройства 1 создан тег sensorTemp типа Float по адресу 2200. Выбраны Holding Registers и функция чтения 0x03. Синусоидальное поведение задано амплитудой 55, периодом 75 мс и смещением 20 (Рисунок 1.2). В Owen OPC Server температура настроена как Float по тому же адресу (Рисунок 1.3).')
fig('Конфигурация датчика ДХт-RS в MTCP-эмуляторе',2)
fig('Настройка датчика в OWEN OPC',3)
heading('1.2 Эмуляция ТРМ148',True)
para('Для ТРМ148 с адресом устройства 2 создан тег PIDtemp типа Float по адресу 4200. Скрипт присваивает ему значение sensorTemp (Рисунок 1.4). В Owen OPC Server для канала 1 указаны Holding Registers, функция чтения 0x03 и адрес 4200; включены параметры «Младшим байтом вперёд» и «Младшим регистром вперёд» (Рисунок 1.5).')
fig('Конфигурация ТРМ148 в MTCP-эмуляторе',4)
fig('Конфигурация ТРМ148 в OWEN OPC',5)
heading('1.3 Настройка температурного тега ТРМ200',True)
para('Для ТРМ200 с адресом устройства 3 создан тег readTemp типа Float по адресу 4107. На скриншоте скрипт задаёт значение PIDtemp с прибавлением 2,0 °C (Рисунок 1.6). В Owen OPC Server для входа 2 выбран доступ только на чтение, тип Float, область Holding Registers, функция 0x03 и адрес 4107 (Рисунок 1.7).')
fig('Конфигурация ТРМ200 (1) в MTCP-эмуляторе',6)
fig('Конфигурация ТРМ200 (1) в OWEN OPC',7)
heading('1.4 Настройка признака перегрева',True)
para('Для тега Overheat по адресу 4110.0 выбран тип Bool. Скрипт устанавливает True при температуре readTemp выше 50 °C, иначе — False (Рисунок 1.8). В Owen OPC Server для входа 1 настроены тип Boolean, адрес 4110 и функция чтения 0x03 (Рисунок 1.9).')
fig('Конфигурация ТРМ200 (2) в MTCP-эмуляторе',8,10.5)
fig('Конфигурация ТРМ200 (2) в OWEN OPC',9,10.5)
x=para('Вывод. Настроены три эмулируемых устройства, температурные теги и признак перегрева. Заданы зависимости тегов и соответствующие адреса чтения в Owen OPC Server.')
footer=s.footer.paragraphs[0];footer.alignment=1
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
d.core_properties.title='Практическая работа №3 по промышленным сетям и протоколам'
d.save(p/'Отчет по практической работе №3.docx')
print('Created')



