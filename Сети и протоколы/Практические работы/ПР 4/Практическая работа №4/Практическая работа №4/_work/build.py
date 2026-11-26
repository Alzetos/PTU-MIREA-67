from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile,ZIP_DEFLATED
from docx import Document
from docx.shared import Cm,Pt,RGBColor
import hashlib
p=Path(__file__).resolve().parent.parent
ref=p.parent/'Практическая работа №3'/'Отчет по практической работе №3.docx'
d=Document(ref); body=d.element.body; first=d.paragraphs[18]._p
cut=list(body).index(first)
for el in list(body)[cut:-1]:body.remove(el)
for t in body.xpath('.//w:t'):
 if t.text:t.text=t.text.replace('РАБОТЕ №3','РАБОТЕ №4')
def para(text,bold=False,size=14,new=False):
 x=d.add_paragraph();f=x.paragraph_format
 f.first_line_indent=Cm(1.25);f.line_spacing=1.5;f.space_before=Pt(0);f.space_after=Pt(0);f.widow_control=True;f.page_break_before=new;x.alignment=3
 r=x.add_run(text);r.font.name='Times New Roman';r.font.size=Pt(size);r.bold=bold;r.font.color.rgb=RGBColor(0,0,0)
 return x
def head(t,new=False):
 x=para(t,True,16,new);x.paragraph_format.space_before=Pt(15);x.paragraph_format.space_after=Pt(10);x.paragraph_format.keep_with_next=True
def fig(name,n,width=13):
 x=para('');x.alignment=1;f=x.paragraph_format;f.first_line_indent=Cm(0);f.line_spacing=1;f.keep_with_next=True
 x.add_run().add_picture(str(p/'Скриншоты'/f'{name}.png'),width=Cm(width))
 x=para(f'Рисунок {n} – {name}',True,12);x.alignment=1;f=x.paragraph_format;f.first_line_indent=Cm(0);f.line_spacing=1;f.space_after=Cm(.6);f.keep_together=True
para('Практическая работа №4.',new=True)
para('Цель работы — настроить эмуляцию уставки температуры, организовать её чтение в Owen OPC Server и проверить передачу изменённого значения.')
x=para('Задание');x.runs[0].italic=True
for t in ['Эмулировать поведение тегов уставок.','Читать теги уставок в Owen OPC Server.','Изменять значения уставок температур в режиме эмуляции.']:para('— '+t)
head('1 Конфигурация проекта')
para('За основу взят проект практической работы №3. В проекте «Практика 4» сохранены устройства ТРМ148, ДХт-RS и ТРМ200. Для узла выбран протокол Modbus RTU, порт COM4, скорость 9600 бит/с, 8 бит данных, без проверки чётности и один стоповый бит (Рисунок 1). Эмулятор работает через COM7.')
fig('Конфигурация проекта',1,15)
head('2 Настройка тега уставки',True)
para('В эмуляторе для ТРМ148 с адресом устройства 2 добавлен тег Ustavka типа Float по адресу 4400. Выбраны Holding Registers, функция чтения 0x03 и ручной ввод данных. Начальное значение составляет 50 °C (Рисунок 2).')
fig('Конфигурация тега уставки в MTCP-эмуляторе',2,12)
para('В Owen OPC Server добавлен тег «Уставка» типа Float по адресу 4400 с доступом «Чтение/Запись». Указаны функции 0x03 для чтения и 0x10 для записи; включены параметры «Младшим байтом вперёд» и «Младшим регистром вперёд» (Рисунок 3).')
fig('Добавление нового тега уставки',3,12)
head('3 Проверка чтения и изменения уставки',True)
para('После запуска опроса значение уставки 50 °C отображается одновременно в эмуляторе и Owen OPC Server. Качество тега — GOOD (Рисунок 4).')
fig('Значение уставки 50',4,12)
para('В режиме эмуляции значение уставки изменено на 75 °C. Owen OPC Server отображает новое значение 75 с качеством GOOD, что подтверждает чтение изменённой уставки (Рисунок 5).')
fig('Значение уставки 75',5,12)
para('Вывод. Создан тег уставки температуры для ТРМ148 и настроено его чтение по Modbus RTU. Передача значений 50 и 75 °C из эмулятора в Owen OPC Server подтверждена результатами опроса.')
tmp=p/'_work'/'assembled.docx';d.save(tmp)
# Preserve reference package parts byte-for-byte except content and image relationships.
base={n:ZipFile(ref).read(n) for n in ZipFile(ref).namelist()};z=ZipFile(tmp)
for n in z.namelist():
 if n in ('word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml') or n not in base:base[n]=z.read(n)
out=p/'Отчет по практической работе №4.docx'
with ZipFile(out,'w',ZIP_DEFLATED) as z:
 for n,b in base.items():z.writestr(n,b)
(p/'_work'/'artifact.md').write_text(f'Reference: {ref}\nSHA256 {hashlib.sha256(ref.read_bytes()).hexdigest()}\nTitle preserved verbatim except work number. A4 margins 30/15/20/20 mm inherited, body TNR14 justified 1.5 with 1.25cm indent; source headings TNR16 bold; captions TNR12 bold centered. Same first-page template with tables and coat of arms. Body slots replaced: objective, three assigned tasks, project configuration, tag configuration, two reading checks and conclusion. Five original PNGs retained. All source opaque parts preserved; only body, image relationships and image content types may change.\n',encoding='utf-8')
print('Created')

