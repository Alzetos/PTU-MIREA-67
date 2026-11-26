from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "_work"
REFERENCE = WORK / "title_reference.docx"
OUTPUT = ROOT / "Отчет по практической работе №1 Мальтийский механизм.docx"
PREVIEW = WORK / "m3d_preview.png"


def set_run_font(run, size=14, bold=False, italic=False, name="Times New Roman"):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        rfonts.set(qn(f"w:{attr}"), name)


def format_body_paragraph(p, first_line=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Cm(1.25) if first_line else Cm(0)
    for run in p.runs:
        set_run_font(run)


def body(text=""):
    p = doc.add_paragraph()
    r = p.add_run(text)
    set_run_font(r)
    format_body_paragraph(p)
    return p


def heading1(text):
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = True
    p.paragraph_format.left_indent = Cm(1.25)
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    set_run_font(r, bold=True)
    return p


def heading2(text):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, bold=True)
    return p


def equation(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(3)
    math_para = OxmlElement("m:oMathPara")
    math = OxmlElement("m:oMath")
    mr = OxmlElement("m:r")
    mrpr = OxmlElement("m:rPr")
    sty = OxmlElement("m:sty")
    sty.set(qn("m:val"), "p")
    mrpr.append(sty)
    mt = OxmlElement("m:t")
    mt.text = text
    mr.append(mrpr)
    mr.append(mt)
    math.append(mr)
    math_para.append(math)
    p._p.append(math_para)
    return p


def set_cell_margins(cell, top=90, start=90, bottom=90, end=90):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcMar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tcMar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = tblPr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tblPr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = OxmlElement(f"w:{edge}")
        tag.set(qn("w:val"), "single")
        tag.set(qn("w:sz"), "8")
        tag.set(qn("w:space"), "0")
        tag.set(qn("w:color"), "000000")
        borders.append(tag)


def add_table(headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    trPr.append(repeat)
    for i, text in enumerate(headers):
        cell = hdr.cells[i]
        if widths:
            cell.width = Cm(widths[i])
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_margins(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(text)
        set_run_font(r, size=12, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            if widths:
                cells[i].width = Cm(widths[i])
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cells[i])
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(text))
            set_run_font(r, size=12)
    after = doc.add_paragraph()
    after.paragraph_format.space_after = Pt(0)
    return table


doc = Document(REFERENCE)

# New body section; the title-page objects remain untouched.
section = doc.add_section(WD_SECTION.NEW_PAGE)
section.top_margin = Cm(2)
section.bottom_margin = Cm(2)
section.left_margin = Cm(3)
section.right_margin = Cm(1)
section.header_distance = Cm(1.25)
section.footer_distance = Cm(1.25)

heading1("1 Цель и исходные данные")
body("Цель работы — рассчитать основные параметры внешнего мальтийского механизма по исходным данным варианта 17, определить требования к его геометрии и оценить соответствие разработанной модели условиям работы механизма.")
body("Мальтийский механизм преобразует непрерывное вращение ведущего диска в периодическое движение ведомого звена — мальтийского креста. За один оборот ведущего диска крест поворачивается на один угловой шаг, после чего остаётся неподвижным до следующего зацепления.")
heading2("1.1 Исходные данные варианта 17")
add_table(
    ["Параметр", "Обозначение", "Значение"],
    [
        ["Продолжительность цикла", "Tк", "1,15 с"],
        ["Момент сопротивления", "Mс", "95 Н·м"],
        ["Число пазов креста", "z", "3"],
        ["Межосевое расстояние", "a", "200 мм"],
        ["Диаметр ведущего пальца", "dп", "12 мм"],
        ["Диаметральный зазор", "Δ", "4 мм"],
        ["Технологический запас по длине", "δ", "2 мм"],
    ],
    [8.5, 3.0, 4.0],
)
body("В расчёте рассматривается внешний мальтийский механизм с равномерным вращением ведущего звена. Один цикл соответствует одному полному обороту ведущего диска.")

heading1("2 Расчёт цикла работы механизма")
heading2("2.1 Угловой шаг мальтийского креста")
body("За одно включение крест поворачивается на угол, равный отношению полного оборота к числу пазов:")
equation("Δψ = 360° / z = 360° / 3 = 120°.")
body("Следовательно, после каждого зацепления крест занимает следующее фиксированное положение, поворачиваясь на 120°.")

heading2("2.2 Углы движения и выстоя")
body("Угол поворота ведущего диска, в пределах которого палец находится в пазу и перемещает крест, определяется выражением:")
equation("Φдв = 180° − 360° / z = 180° − 360° / 3 = 60°.")
body("Оставшаяся часть оборота ведущего диска соответствует выстою креста:")
equation("Φвыс = 360° − Φдв = 360° − 60° = 300°.")

heading2("2.3 Продолжительность движения и выстоя")
body("Ведущий диск вращается равномерно, поэтому продолжительности движения и выстоя пропорциональны соответствующим углам:")
equation("tдв = Tк · Φдв / 360° = 1,15 · 60 / 360 = 0,192 с;")
equation("tвыс = Tк − tдв = 1,15 − 0,192 = 0,958 с.")
body("Проверка: 0,192 + 0,958 = 1,150 с, что соответствует заданной продолжительности цикла. Крест движется 16,67 % времени цикла и находится в выстое 83,33 % времени.")

heading2("2.4 Скорость ведущего звена")
equation("n1 = 60 / Tк = 60 / 1,15 = 52,17 об/мин;")
equation("ω1 = 2π / Tк = 2π / 1,15 = 5,46 рад/с.")
body("Подробное исследование изменения скорости и ускорения креста по углу поворота ведущего звена не требуется условиями работы; для конструирования используются рассчитанные параметры цикла и геометрические зависимости.")

heading2("2.5 Итоговые параметры цикла")
add_table(
    ["Параметр", "Результат"],
    [
        ["Угловой шаг креста", "120°"],
        ["Угол движения ведущего диска", "60°"],
        ["Угол выстоя", "300°"],
        ["Время движения", "0,192 с"],
        ["Время выстоя", "0,958 с"],
        ["Частота вращения ведущего диска", "52,17 об/мин"],
        ["Угловая скорость ведущего диска", "5,46 рад/с"],
    ],
    [11.5, 4.0],
)

heading1("3 Геометрический расчёт")
body("Расчётная схема внешнего мальтийского механизма задаётся межосевым расстоянием a = 200 мм, радиусом r расположения ведущего пальца и расстоянием R от оси креста до центра пальца в момент входа или выхода из паза. Для трёхпазового креста половина углового шага равна:")
equation("α = 180° / z = 180° / 3 = 60°.")

heading2("3.1 Радиус расположения ведущего пальца")
equation("r = a · sin α = 200 · sin 60° = 173,21 мм.")
body("Центр ведущего пальца должен располагаться на окружности радиусом 173,21 мм относительно оси ведущего диска.")

heading2("3.2 Положение пальца относительно креста")
body("Расстояние от оси креста до центра пальца в момент входа в паз и выхода из него равно:")
equation("R = a · cos α = 200 · cos 60° = 100,00 мм.")
body("Минимальное расстояние от оси креста до центра пальца достигается в среднем положении:")
equation("smin = a − r = 200 − 173,21 = 26,79 мм.")
body("Рабочее перемещение центра пальца вдоль паза составляет:")
equation("lраб = R − smin = 100,00 − 26,79 = 73,21 мм.")

heading2("3.3 Размеры паза")
body("Если диаметр ведущего пальца обозначить dп, а диаметральный зазор между пальцем и пазом — Δ, ширина паза определяется выражением:")
equation("bпаза = dп + Δ = 12 + 4 = 16 мм.")
body("Конструктивная длина паза должна быть больше рабочего перемещения пальца и учитывать его радиус, зазор и технологический запас:")
equation("Lпаза ≥ 73,21 + 12 + 2 · 2 = 89,21 мм,")
body("где δ — запас длины у крайних положений пальца. Радиус закругления закрытого конца паза принимается не меньше половины его ширины:")
equation("ρпаза ≥ bпаза / 2 = 16 / 2 = 8 мм.")

heading2("3.4 Основные геометрические соотношения")
add_table(
    ["Параметр", "Расчётное значение"],
    [
        ["Угловой шаг пазов", "120°"],
        ["Межосевое расстояние a", "200,00 мм"],
        ["Радиус расположения пальца r", "173,21 мм"],
        ["Радиус положения входа и выхода R", "100,00 мм"],
        ["Минимальное положение центра пальца smin", "26,79 мм"],
        ["Рабочее перемещение пальца lраб", "73,21 мм"],
        ["Диаметр ведущего пальца dп", "12,00 мм"],
        ["Диаметральный зазор Δ", "4,00 мм"],
        ["Технологический запас δ", "2,00 мм"],
        ["Ширина паза", "16,00 мм"],
        ["Минимальная конструктивная длина паза", "89,21 мм"],
        ["Минимальный радиус закругления конца паза", "8,00 мм"],
    ],
    [10.5, 5.0],
)
body("При принятом межосевом расстоянии 200 мм, диаметре пальца 12 мм, диаметральном зазоре 4 мм и технологическом запасе 2 мм ширина паза составляет 16 мм, а его минимальная конструктивная длина — 89,21 мм.")

heading1("4 Нагрузочный расчёт и требования к конструкции")
heading2("4.1 Приведённый момент на ведущем звене")
body("При квазистатическом расчёте без учёта инерции максимальное отношение угловых перемещений для трёхпазового механизма равно:")
equation("imax = sin 60° / (1 − sin 60°) = 6,464.")
body("Максимальный расчётный момент на ведущем валу:")
equation("M1 max = Mс · imax = 95 · 6,464 = 614,1 Н·м.")
body("При выборе привода значение увеличивают с учётом КПД, трения, ударной нагрузки и коэффициента запаса. Инерционная составляющая определяется после назначения массы и момента инерции ведомых деталей.")

heading2("4.2 Сила взаимодействия пальца и паза")
body("Наибольшая сила возникает при минимальном плече smin. Если a выражено в метрах, статическая оценка силы имеет вид:")
equation("Fn max ≈ Mс / (a − r) = 95 / 0,02679 = 3546 Н.")
body("Таким образом, расчётная статическая сила взаимодействия пальца со стенкой паза составляет приблизительно 3,55 кН.")
body("Площадь поперечного сечения пальца диаметром 12 мм:")
equation("A = πdп² / 4 = π · 12² / 4 = 113,10 мм².")
body("При одноплоскостном срезе расчётное касательное напряжение равно:")
equation("τ = Fn max / A = 3546 / 113,10 = 31,35 МПа.")
body("Если палец работает на двойной срез, напряжение составляет 15,68 МПа. Полученные значения необходимо сравнивать с допускаемым напряжением выбранного материала. Дополнительно палец проверяют на изгиб, а стенки паза — на смятие; для этих проверок требуются длина консольной части пальца, толщина креста и материал деталей.")

heading2("4.3 Конструктивные требования")
for item in [
    "три паза должны располагаться равномерно с угловым шагом 120°;",
    "продольная ось каждого паза должна проходить через ось вращения креста;",
    "между закрытым концом паза и центральным отверстием должна сохраняться прочная перемычка;",
    "ширина паза должна учитывать рабочий зазор относительно ведущего пальца;",
    "закругление закрытого конца паза должно соответствовать траектории и диаметру пальца;",
    "фиксирующие поверхности креста и ведущего диска не должны пересекаться во время рабочего хода;",
    "в крайних положениях палец должен входить в паз и выходить из него без заклинивания.",
]:
    p = doc.add_paragraph(style=None)
    p.paragraph_format.left_indent = Cm(1.25)
    p.paragraph_format.first_line_indent = Cm(-0.5)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("– " + item)
    set_run_font(r)

heading1("5 Проверка трёхмерной модели")
body("Файл «Мальтийский механизм.m3d» создан в учебной версии КОМПАС-3D v24. По сохранённому виду модели установлено, что построен трёхпазовый мальтийский крест, соответствующий варианту 17 по числу пазов.")
if PREVIEW.exists():
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.add_run().add_picture(str(PREVIEW), width=Cm(9.5))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = Cm(0)
    cap.paragraph_format.space_after = Pt(6)
    r = cap.add_run("Рисунок 1 – Сохранённый вид модели мальтийского креста")
    set_run_font(r, bold=True)

heading2("5.1 Соответствие расчётной схеме")
add_table(
    ["Проверяемый признак", "Результат"],
    [
        ["Количество радиальных пазов", "Соответствует: 3"],
        ["Равномерность расположения пазов", "Визуально соответствует шагу 120°"],
        ["Направление осей пазов", "Пазы ориентированы к центру креста"],
        ["Форма закрытых концов пазов", "Выполнены закругления"],
        ["Ведущий диск и палец", "В файле не представлены"],
        ["Фиксирующий сектор", "В файле не представлен"],
        ["Сборочные сопряжения и проверка коллизий", "Не представлены"],
    ],
    [9.5, 6.0],
)
body("Геометрия креста по числу и расположению пазов согласуется с вариантом 17. Вместе с тем файл представляет отдельный крест или его исходный эскиз, а не полную сборку механизма. Поэтому по представленному файлу нельзя подтвердить зазор между пальцем и пазом, межосевое расстояние, отсутствие коллизий с фиксирующим сектором и правильность работы механизма в движении.")
body("Для завершения трёхмерной модели следует добавить ведущий диск с пальцем, фиксирующую поверхность и основание с двумя осями, задать межосевое расстояние a = 200 мм и проверить прохождение полного оборота ведущего звена.")

heading1("Заключение")
body("Для варианта 17 рассчитан трёхпазовый внешний мальтийский механизм. За один цикл продолжительностью 1,15 с крест поворачивается на 120°. Движение продолжается 0,192 с при повороте ведущего звена на 60°, а выстой — 0,958 с при повороте на 300°. Частота вращения ведущего диска равна 52,17 об/мин.")
body("При межосевом расстоянии a = 200 мм и диаметре пальца dп = 12 мм получены основные геометрические размеры: радиус расположения пальца r = 173,21 мм, расстояние до центра пальца в момент входа и выхода R = 100,00 мм, минимальное положение центра пальца smin = 26,79 мм, рабочее перемещение по пазу lраб = 73,21 мм. При Δ = 4 мм и δ = 2 мм ширина паза равна 16 мм, а минимальная конструктивная длина — 89,21 мм. Максимальный квазистатический момент на ведущем валу без учёта инерции и потерь составляет 614,1 Н·м, статическая сила взаимодействия пальца со стенкой паза — около 3,55 кН, напряжение одноплоскостного среза пальца — 31,35 МПа.")
body("Проверка модели показала соответствие числа пазов и общей симметрии исходным данным варианта. Для полной проверки работоспособности необходимо дополнить файл ведущим звеном, фиксирующим сектором и сборочными сопряжениями.")

heading1("Список использованных источников")
sources = [
    "1. Артоболевский И. И. Теория механизмов и машин: учебник для вузов.",
    "2. Задание для самостоятельного решения по практической работе №1 «Мальтийский механизм».",
    "3. Модель «Мальтийский механизм.m3d», КОМПАС-3D v24 Учебная версия.",
]
for src in sources:
    p = body(src)
    p.paragraph_format.first_line_indent = Cm(0)

doc.save(OUTPUT)
print(OUTPUT)
