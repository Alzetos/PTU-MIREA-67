from pathlib import Path
from copy import deepcopy
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Cm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent
doc = Document(ROOT / '_work' / 'title_reference.docx')
out = ROOT / 'Хейло_практическая_работа_1_мальтийский_механизм_вариант_10.docx'
sec = doc.add_section(WD_SECTION.NEW_PAGE)
sec.top_margin = sec.bottom_margin = Cm(2)
sec.left_margin = Cm(3)
sec.right_margin = Cm(1)

def fmt(p, first=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=0):
    p.alignment = align
    f=p.paragraph_format
    f.first_line_indent=Cm(1.25) if first else Cm(0)
    f.line_spacing=1.5
    f.space_before=Pt(before); f.space_after=Pt(after)
    return p

def run(p,s,bold=False,size=14):
    r=p.add_run(s);r.font.name='Times New Roman';r.font.size=Pt(size);r.bold=bold
    return r

def body(s):
    p=fmt(doc.add_paragraph());run(p,s);return p

def h1(s):
    p=fmt(doc.add_paragraph(),False,WD_ALIGN_PARAGRAPH.LEFT,0,6)
    p.paragraph_format.page_break_before=True
    p.paragraph_format.left_indent=Cm(1.25)
    p.paragraph_format.keep_with_next=True
    run(p,s,True);return p

def h2(s):
    p=fmt(doc.add_paragraph(),False,WD_ALIGN_PARAGRAPH.LEFT,6,3)
    p.paragraph_format.keep_with_next=True
    run(p,s,True);return p

def eq(s):
    p=fmt(doc.add_paragraph(),False,WD_ALIGN_PARAGRAPH.CENTER,3,3)
    mp=OxmlElement('m:oMathPara');m=OxmlElement('m:oMath')
    # A genuine, editable Word equation, with each formula stored in Office Math XML.
    rr=OxmlElement('m:r');pr=OxmlElement('m:rPr');sty=OxmlElement('m:sty');sty.set(qn('m:val'),'p');pr.append(sty);rr.append(pr)
    t=OxmlElement('m:t');t.text=s;rr.append(t);m.append(rr);mp.append(m);p._p.append(mp)
    return p

def table(caption, headers, rows):
    p=fmt(doc.add_paragraph(),False,WD_ALIGN_PARAGRAPH.LEFT,6,6);run(p,caption)
    t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=True
    pr=t._tbl.tblPr;bs=OxmlElement('w:tblBorders')
    for side in ('top','left','bottom','right','insideH','insideV'):
        e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'6');bs.append(e)
    pr.append(bs)
    hr=t.rows[0];repeat=OxmlElement('w:tblHeader');repeat.set(qn('w:val'),'true');hr._tr.get_or_add_trPr().append(repeat)
    for j,x in enumerate(headers):
        p=fmt(hr.cells[j].paragraphs[0],False,WD_ALIGN_PARAGRAPH.CENTER)
        run(p,x,True,12)
    for row in rows:
        cs=t.add_row().cells
        for j,x in enumerate(row):
            cs[j].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=fmt(cs[j].paragraphs[0],False,WD_ALIGN_PARAGRAPH.LEFT if j==0 else WD_ALIGN_PARAGRAPH.CENTER)
            run(p,str(x),size=12)
    p=doc.add_paragraph();p.paragraph_format.space_after=Pt(6)

h1('1 Цель работы и исходные данные')
body('Цель работы — рассчитать внешний мальтийский механизм для варианта 10, определить параметры его рабочего цикла и основные размеры, необходимые для построения модели и чертежа мальтийского креста.')
body('По заданию один цикл соответствует одному обороту ведущего диска. В течение части оборота палец ведёт крест через паз; после выхода пальца крест находится в выстое.')
table('Таблица 1 – Исходные данные варианта 10', ['Величина','Обозначение','Значение'], [
    ('Продолжительность цикла','Tк','1,40 с'),('Момент сопротивления','Mс','120 Н·м'),('Число пазов','z','6')])
body('Для численного расчёта геометрии принят тот же масштаб, что в имеющемся образце: межосевое расстояние a = 200 мм, диаметр пальца dп = 12 мм, диаметральный зазор Δ = 4 мм, запас длины паза на каждом конце δ = 2 мм. Эти величины отсутствуют в таблице задания; их следует согласовать с размерами модели или уточнить у преподавателя.')

h1('2 Расчёт рабочего цикла')
h2('2.1 Угловой шаг и доли цикла')
body('За один цикл крест поворачивается на один пазовый шаг:')
eq('Δψ = 360°/z = 360°/6 = 60°.')
body('Половина шага, используемая в геометрическом расчёте, равна:')
eq('α = Δψ/2 = 180°/z = 180°/6 = 30°.')
body('Угол поворота ведущего звена во время контакта пальца с пазом:')
eq('φдв = 180° − 360°/z = 180° − 60° = 120°.')
body('Угол, соответствующий выстою креста:')
eq('φвыс = 360° − φдв = 360° − 120° = 240°.')
eq('φдв/360° = 120°/360° = 1/3 = 33,33 %;   φвыс/360° = 2/3 = 66,67 %.')
h2('2.2 Время движения и выстоя')
body('При постоянной скорости ведущего диска продолжительность каждого этапа пропорциональна углу его поворота:')
eq('tдв = Tк·φдв/360° = 1,40·120°/360° = 0,4667 с.')
eq('tвыс = Tк·φвыс/360° = 1,40·240°/360° = 0,9333 с.')
eq('tдв + tвыс = 0,4667 + 0,9333 = 1,4000 с = Tк.')
h2('2.3 Скорость ведущего диска и средняя скорость креста')
eq('n₁ = 60/Tк = 60/1,40 = 42,86 об/мин.')
eq('ω₁ = 2π/Tк = 2π/1,40 = 4,488 рад/с.')
eq('ω₂ ср = (π/3)/0,4667 = 2,244 рад/с.')
body('Последняя величина — средняя угловая скорость креста только за время его движения. Мгновенная скорость изменяется в пределах рабочего хода.')

h1('3 Геометрический расчёт')
body('Для внешнего мальтийского механизма радиус траектории центра ведущего пальца определяется межосевым расстоянием и половиной углового шага креста.')
h2('3.1 Радиус пальца и положения в пазу')
eq('r = a·sin α = 200·sin 30° = 100,00 мм.')
body('Расстояние от оси креста до центра пальца в момент входа в паз и выхода из него:')
eq('R = a·cos α = 200·cos 30° = 173,21 мм.')
body('В среднем положении центр пальца ближе всего к оси креста:')
eq('smin = a − r = 200 − 100 = 100,00 мм.')
body('Рабочий ход центра пальца вдоль паза:')
eq('lраб = R − smin = 173,21 − 100,00 = 73,21 мм.')
body('Проверка геометрического треугольника:')
eq('r² + R² = 100² + 173,21² ≈ 40 000 мм² = a².')
h2('3.2 Размеры паза')
body('При принятых диаметре пальца и диаметральном зазоре ширина паза составляет:')
eq('b = dп + Δ = 12 + 4 = 16 мм.')
body('Минимальная длина паза с учётом диаметра пальца и запаса по обоим крайним положениям:')
eq('L ≥ lраб + dп + 2δ = 73,21 + 12 + 2·2 = 89,21 мм.')
body('Минимальный радиус закругления закрытого конца паза:')
eq('ρ ≥ b/2 = 16/2 = 8 мм.')

h1('4 Оценка нагрузки')
body('Расчёт выполнен квазистатически: инерция креста, трение и удар при входе пальца в паз не учитываются. Поэтому результаты служат предварительной оценкой и не являются окончательным расчётом привода или прочности.')
h2('4.1 Момент на ведущем валу')
body('Для принятой расчётной схемы максимальное передаточное отношение угловых скоростей определяется половиной шага креста:')
eq('i_max = sin α/(1 − sin α) = sin 30°/(1 − sin 30°) = 0,5/0,5 = 1,000.')
eq('M₁ max = Mс·i_max = 120·1,000 = 120 Н·м.')
h2('4.2 Сила на пальце и напряжение среза')
body('Оценка силы по наименьшему плечу действия относительно оси креста:')
eq('F_max ≈ Mс/smin = 120/0,100 = 1 200 Н = 1,20 кН.')
body('Площадь круглого сечения пальца диаметром 12 мм:')
eq('A = πdп²/4 = π·12²/4 = 113,10 мм².')
eq('τ₁ = F_max/A = 1 200/113,10 = 10,61 МПа.')
eq('τ₂ = F_max/(2A) = 1 200/(2·113,10) = 5,31 МПа.')
body('Значение τ₁ относится к одному срезу, τ₂ — к двум срезам. Для заключения о прочности требуются схема закрепления пальца, материал, толщина креста и проверка изгиба и смятия.')

h1('5 Построение модели и чертежа')
body('На чертеже мальтийского креста необходимо расположить шесть пазов с шагом 60°, провести их оси через центр вращения, указать ширину и длину пазов и проверить перемычку между пазом и центральным отверстием. Расчётные размеры следует сопоставить с фактическими размерами модели преподавателя.')
body('Место для скриншота модели, измерений и чертежа мальтийского креста. Скриншот и измеренные размеры добавляются исполнителем после проверки модели в КОМПАС-3D.')

h1('Заключение')
body('Для варианта 10 получен шестипазовый мальтийский механизм с угловым шагом 60°. При цикле 1,40 с движение креста длится 0,4667 с, выстой — 0,9333 с. Ведущий диск вращается с частотой 42,86 об/мин.')
body('Для принятого межосевого расстояния 200 мм рассчитаны радиус пальца 100,00 мм и рабочее перемещение пальца в пазу 73,21 мм. При дополнительно принятых размерах пальца и зазорах ширина паза составляет 16 мм, минимальная длина — 89,21 мм. Предварительная статическая сила составляет 1,20 кН. Перед сдачей требуется вставить собственный скриншот, фактические измерения модели и чертёж.')

doc.save(out)
print(out)
