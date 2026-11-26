"""ОКТО КР1, вариант 05. Расчётная проверка, не управление оборудованием.

Python 3.10+; только стандартная библиотека.
Запуск: python check_system.py --outdir results
Проверка другого режима: python check_system.py --contact-seconds 120
Все выбранные параметры являются проектными, а не измеренными.
"""
from __future__ import annotations
import argparse
import csv
import json
from dataclasses import dataclass, replace
from math import acos, ceil, hypot, isclose, pi, sin, sqrt, radians
from pathlib import Path
import unittest

@dataclass(frozen=True)
class Config:
    shift: float = 28800.0
    target: int = 15000
    cycle: float = 1.64
    scan: float = 0.32
    feed: float = 0.44
    cut: float = 0.28
    assemble: float = 0.60
    index: float = 0.18
    wash: float = 3.0
    contact: float = 60.0
    dry: float = 1.0
    wash_slots: int = 2
    contact_slots: int = 37
    dry_slots: int = 2
    inspection_slots: int = 1
    ready_slots: int = 1
    availability: float = 0.90
    yield_fraction: float = 0.98
    diameter: float = 9.5
    measurement_error: float = 0.10
    displacement: float = 0.50
    friction: float = 0.50
    force_cut: float = 50.0
    safety: float = 2.0
    jaw_force: float = 120.0
    knife_start: float = 0.76
    knife_end: float = 1.04
    index_start: float = 1.34
    finishing_slots: int = 10

    @property
    def cassettes(self):
        return 1 + self.wash_slots + self.contact_slots + self.dry_slots + self.inspection_slots + self.ready_slots

def circle_overlap(distance, r1, r2):
    if min(r1, r2) <= 0 or distance < 0:
        raise ValueError("Радиусы должны быть положительными, смещение неотрицательным")
    if distance >= r1 + r2:
        return 0.0
    if distance <= abs(r1 - r2):
        return pi * min(r1, r2) ** 2
    clamp = lambda x: max(-1.0, min(1.0, x))
    a = acos(clamp((distance ** 2 + r1 ** 2 - r2 ** 2) / (2 * distance * r1)))
    b = acos(clamp((distance ** 2 + r2 ** 2 - r1 ** 2) / (2 * distance * r2)))
    root = (-distance + r1 + r2) * (distance + r1 - r2) * (distance - r1 + r2) * (distance + r1 + r2)
    return r1 * r1 * a + r2 * r2 * b - 0.5 * sqrt(max(0.0, root))

def overlap_fraction(d1, d2, distance):
    return circle_overlap(distance, d1 / 2, d2 / 2) / (pi * (max(d1, d2) / 2) ** 2)

def interval_lower_bound(d1, d2, error=0.1, distance=0.5):
    """Точная нижняя граница для кругов при distance < min(radius).

    Для фиксированного большего круга увеличение меньшего повышает q.
    Для фиксированного меньшего круга, содержащего центр большего,
    увеличение большего уменьшает q (вложенность после нормирования).
    Достаточно двух допустимых углов: (L1,U2) и (U1,L2).
    Вне области доказательства автоматическое принятие запрещено.
    """
    if error < 0 or min(d1, d2) - error <= 2 * distance:
        raise ValueError("Интервал вне области доказанного критерия")
    l1, u1, l2, u2 = d1 - error, d1 + error, d2 - error, d2 + error
    candidates = []
    if l1 <= u2:
        candidates.append(overlap_fraction(l1, u2, distance))
    if l2 <= u1:
        candidates.append(overlap_fraction(u1, l2, distance))
    return min(candidates)

def offset_limit(diameter=9.5, minimum=0.90):
    lo, hi = 0.0, diameter
    for _ in range(90):
        mid = (lo + hi) / 2
        if overlap_fraction(diameter, diameter, mid) >= minimum:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

def simpson_overlap(distance, radius=4.75, n=20000):
    # Независимое интегрирование по y. Интегрируем половину линзы.
    ymax = sqrt(radius * radius - (distance / 2) ** 2)
    def width(y):
        return max(0.0, 2 * sqrt(max(0.0, radius * radius - y * y)) - distance)
    h = ymax / n
    return 2 * h / 3 * (width(0) + width(ymax) + sum((4 if i % 2 else 2) * width(i*h) for i in range(1, n)))

def travel(length, speed=2.5, acceleration=30.0):
    if min(speed, acceleration) <= 0 or length < 0:
        raise ValueError("Недопустимые параметры перемещения")
    return 2 * sqrt(length / acceleration) if length <= speed ** 2 / acceleration else length / speed + speed / acceleration

def trajectory_peaks(dx, dy, duration, lift=0.02):
    """Плавное движение в XY и подъём Z; аналитические производные.

    s=10u^3-15u^4+6u^5; u=t/T.
    z=h*s(2u) при u<=0.5; z=h*s(2-2u) при u>=0.5.
    Скорость и ускорение согласованы со стоянкой на обоих концах.
    Возвращает консервативные аналитические границы по максимумам
    каждой компоненты производной на всём отрезке 0<=u<=1.
    Это проверка заданной кривой, не динамическая модель робота.
    """
    distance=hypot(dx,dy)
    return {"velocity_m_s":hypot(1.875*distance,3.75*lift)/duration,
            "acceleration_m_s2":hypot(10*sqrt(3)/3*distance,40*sqrt(3)/3*lift)/duration**2,
            "jerk_m_s3":hypot(60*distance,480*lift)/duration**3}

def shuttle_cycle():
    length,speed,acceleration,jerk=1.3,2.5,30.0,1000.0
    acceleration_time=speed/acceleration+acceleration/jerk
    assert speed >= acceleration**2/jerk
    assert length >= speed*acceleration_time
    return 2*(length/speed+acceleration_time)+.20

def local_axis_peaks(length,duration):
    return 1.875*length/duration,10*sqrt(3)/3*length/duration**2,60*length/duration**3

@dataclass(frozen=True)
class CuttingState:
    doors_closed: bool = True
    emergency_clear: bool = True
    robot_docked: bool = True
    root_present: bool = True
    scion_present: bool = True
    root_grip: bool = True
    scion_grip: bool = True
    cassette_locked: bool = True
    cassette_ready: bool = True
    extraction_ready: bool = True
    output_reserved: bool = True
    ids_valid: bool = True

def cut_allowed(state):
    return all(vars(state).values())

def move_allowed(left_knife_home, right_knife_home, safety_ok):
    return left_knife_home and right_knife_home and safety_ok

def choose_pair(roots, scions, now, timeout=120.0):
    # Записи с истёкшим сроком удаляет пересортировка, не эта функция.
    valid = lambda x: x["status"] == "free" and now - x["arrival"] <= timeout
    candidates = []
    for root in roots:
        for scion in scions:
            if not (valid(root) and valid(scion)):
                continue
            try:
                q = interval_lower_bound(root["diameter"], scion["diameter"])
            except ValueError:
                continue
            if q >= 0.90:
                candidates.append((min(root["arrival"], scion["arrival"]), -q, root["id"], scion["id"], root, scion))
    if not candidates:
        return None
    winner = min(candidates, key=lambda x: x[:4])
    root, scion = winner[-2:]
    root["status"] = scion["status"] = "reserved"
    return root["id"], scion["id"]

def schedule(config=Config()):
    c = config
    if not isclose(c.scan+c.feed+c.cut+c.assemble, c.cycle, abs_tol=1e-12):
        raise ValueError("Сумма операций не равна циклу")
    dwell = lambda n: n*c.cycle - c.index
    sanitation_ok = dwell(c.wash_slots) >= c.wash and dwell(c.contact_slots) >= c.contact and dwell(c.dry_slots) >= c.dry
    resources, events, last_ready = {}, [], [-float("inf")] * c.cassettes
    def reserve(name, start, end, item):
        if end < start or start < resources.get(name, -float("inf")) - 1e-8:
            raise AssertionError(f"Конфликт ресурса {name}, изделие {item}")
        resources[name] = end
        if item < 100:
            events.append((item, name, round(start,6), round(end,6)))
    completed = cuts = 0
    bank_ready = [0.0, -float("inf")]
    bank_free = [c.scan+0.08, 0.0]
    first_output = None
    for k in range(ceil(c.shift/c.cycle)):
        base = k*c.cycle
        bank = k % 2
        assert bank_ready[bank] <= base + 1e-8
        bank_free[bank] = base+c.scan+0.08
        # Готовность кассеты не подменяется номером её позиции.
        cassette = k % c.cassettes
        if base+c.knife_start < last_ready[cassette]-1e-8:
            raise AssertionError("Кассета повторно применена до подтверждённой готовности")
        if not sanitation_ok and k >= c.cassettes:
            break
        reserve("vision", base, base+c.scan, k)
        reserve("robot", base+c.scan, base+c.knife_end+0.56, k)
        reserve("robot", base+c.cycle, base+c.cycle+0.31, k)
        reserve("knife", base+c.knife_start, base+c.knife_end, k)
        reserve("cassette_index", base+c.index_start, base+c.index_start+c.index, k)
        assert c.knife_end + 0.28 <= c.index_start
        # Два шаттла, у каждого две чередующиеся приёмные позиции.
        # Равномерный запуск; один цикл 1.406667 с, до использования банка 2*T.
        shuttle_time = shuttle_cycle()
        for stream in ("root_shuttle", "scion_shuttle"):
            reserve(stream, base, base+shuttle_time, k)
            assert shuttle_time <= c.cycle
        next_bank = 1-bank
        assert bank_free[next_bank] <= base + 1e-8
        bank_ready[next_bank] = base+shuttle_time
        reserve("output_index",base+c.cycle-.04,base+c.cycle,k)
        for position in range(c.finishing_slots):
            start = base+c.cycle+position*c.cycle
            reserve(f"finishing_position_{position}",start,start+c.cycle-.04,k)
        # После применения: 2 мойка, 37 контакт, 2 сушка, 1 контроль.
        ready = base+c.index_start+(c.wash_slots+c.contact_slots+c.dry_slots+c.inspection_slots)*c.cycle
        last_ready[cassette] = ready
        if base+c.knife_end <= c.shift:
            cuts += 1
        finish = base+c.cycle+c.finishing_slots*c.cycle
        if finish <= c.shift + 1e-8:
            completed += 1
            first_output = finish if first_output is None else first_output
    return {"cold_start_completed": completed,"cuts_before_shift_end":cuts,"first_output_seconds":first_output,
            "sanitation_feasible":sanitation_ok,"events":events,"shuttle_time_seconds":shuttle_time}

class SystemTests(unittest.TestCase):
    def test_01_takt(self): self.assertAlmostEqual(Config().shift/Config().target,1.92)
    def test_02_force_total(self): self.assertEqual(50*2/.5,200)
    def test_03_force_jaw(self): self.assertEqual(50*2/(2*.5),100)
    def test_04_dynamic_force(self): self.assertGreaterEqual(120,2*(50+.1*(30+9.81)))
    def test_05_zero_offset(self): self.assertAlmostEqual(overlap_fraction(9.5,9.5,0),1)
    def test_06_no_overlap(self): self.assertEqual(circle_overlap(20,4.75,4.75),0)
    def test_07_containment(self): self.assertAlmostEqual(circle_overlap(0,4,5),pi*16)
    def test_08_symmetry(self): self.assertAlmostEqual(circle_overlap(.5,4.7,4.8),circle_overlap(.5,4.8,4.7))
    def test_09_root(self): self.assertAlmostEqual(offset_limit(),.7468984305,places=9)
    def test_10_substitution(self): self.assertAlmostEqual(overlap_fraction(9.5,9.5,offset_limit()),.9,places=12)
    def test_11_integral(self): self.assertAlmostEqual(simpson_overlap(offset_limit()),.9*pi*4.75**2,places=7)
    def test_12_equal_selected(self): self.assertGreater(overlap_fraction(9.5,9.5,.5),.93)
    def test_13_uncertainty(self): self.assertAlmostEqual(interval_lower_bound(9.5,9.5),.9124715034,places=9)
    def test_14_incompatible(self): self.assertLess(interval_lower_bound(9.5,10.3),.9)
    def test_15_interval_grid(self):
        bound = interval_lower_bound(9.5,9.5)
        for i in range(21):
            for j in range(21): self.assertGreaterEqual(overlap_fraction(9.4+i*.01,9.4+j*.01,.5)+1e-12,bound)
    def test_16_unsupported_interval(self):
        with self.assertRaises(ValueError): interval_lower_bound(.8,1.0)
    def test_17_bad_radius(self):
        with self.assertRaises(ValueError): circle_overlap(0,-1,2)
    def test_18_both_load_banks(self):
        for y in (.10,.18):
            peaks=trajectory_peaks(.2,y+.15,.30)
            self.assertLessEqual(peaks["velocity_m_s"],2.5)
            self.assertLessEqual(peaks["acceleration_m_s2"],30)
            self.assertLessEqual(peaks["jerk_m_s3"],1000)
        peaks=trajectory_peaks(.2,.25,.28)
        self.assertLessEqual(peaks["velocity_m_s"],2.5)
        self.assertLessEqual(peaks["acceleration_m_s2"],30)
        self.assertLessEqual(peaks["jerk_m_s3"],1000)
        for length,duration in [(.04,.09),(.005,.032)]:
            v,a,j=local_axis_peaks(length,duration)
            self.assertLessEqual(v,1.0);self.assertLessEqual(a,30);self.assertLessEqual(j,10000)
        self.assertLessEqual(.09+2*.032,.16)
    def test_19_return(self):
        peaks=trajectory_peaks(.4,.08,.31)
        self.assertLessEqual(peaks["velocity_m_s"],2.5)
        self.assertLessEqual(peaks["acceleration_m_s2"],30)
        self.assertLessEqual(peaks["jerk_m_s3"],1000)
    def test_20_robot_envelope(self): self.assertLess(hypot(.2,.18)+.12+.05,.565)
    def test_21_wash(self): self.assertGreaterEqual(2*1.64-.18,3)
    def test_22_contact(self): self.assertGreaterEqual(37*1.64-.18,60)
    def test_23_dry(self): self.assertGreaterEqual(2*1.64-.18,1)
    def test_24_cassette_count(self): self.assertEqual(Config().cassettes,44)
    def test_25_long_contact(self): self.assertFalse(schedule(replace(Config(),contact=120))["sanitation_feasible"])
    def test_26_small_bath(self): self.assertFalse(schedule(replace(Config(),contact_slots=36))["sanitation_feasible"])
    def test_27_cooling(self): self.assertGreaterEqual(8*1.64-.04,12)
    def test_28_full_shift(self): self.assertGreater(schedule()["cold_start_completed"],17500)
    def test_29_minimum_availability(self): self.assertLess(15000*1.64/(28800*.98),.90)
    def test_30_cut_permits(self): self.assertTrue(cut_allowed(CuttingState()))
    def test_31_each_failed_permit(self):
        for name in vars(CuttingState()): self.assertFalse(cut_allowed(replace(CuttingState(),**{name:False})))
    def test_32_knife_left(self): self.assertFalse(move_allowed(False,True,True))
    def test_33_knife_right(self): self.assertFalse(move_allowed(True,False,True))
    def test_34_emergency(self): self.assertFalse(move_allowed(True,True,False))
    def test_35_move_ready(self): self.assertTrue(move_allowed(True,True,True))
    def test_36_no_pair(self): self.assertIsNone(choose_pair([],[],0))
    def test_37_reserve_no_duplicate(self):
        r=[{"id":"R1","diameter":9.5,"arrival":0,"status":"free"}]
        s=[{"id":"S1","diameter":9.5,"arrival":0,"status":"free"}]
        self.assertEqual(choose_pair(r,s,1),("R1","S1")); self.assertIsNone(choose_pair(r,s,1))
    def test_38_expired(self):
        r=[{"id":"R1","diameter":9.5,"arrival":0,"status":"free"}]
        s=[{"id":"S1","diameter":9.5,"arrival":0,"status":"free"}]
        self.assertIsNone(choose_pair(r,s,121))
    def test_39_fifo(self):
        r=[{"id":"R2","diameter":9.5,"arrival":2,"status":"free"},{"id":"R1","diameter":9.5,"arrival":1,"status":"free"}]
        s=[{"id":"S1","diameter":9.5,"arrival":3,"status":"free"}]
        self.assertEqual(choose_pair(r,s,4),("R1","S1"))
    def test_40_bad_cycle(self):
        with self.assertRaises(ValueError): schedule(replace(Config(),cycle=1.6))
    def test_41_shuttle(self): self.assertLessEqual(shuttle_cycle(),1.64)
    def test_42_cooling_latency(self): self.assertAlmostEqual(schedule()["first_output_seconds"],18.04)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir",type=Path,default=Path(__file__).with_name("results"))
    parser.add_argument("--contact-seconds",type=float,default=60.0)
    args=parser.parse_args()
    if args.contact_seconds <= 0: parser.error("Выдержка должна быть положительной")
    c=replace(Config(),contact=args.contact_seconds)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(SystemTests)
    import io
    stream=io.StringIO()
    run=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    sim=schedule(c)
    events=sim.pop("events")
    root=offset_limit()
    report={"model":"ОКТО КР1 В05, проектная модель", "tests_run":run.testsRun,"tests_ok":run.wasSuccessful(),
        "failures":len(run.failures),"errors":len(run.errors),"cycle_seconds":c.cycle,"takt_seconds":c.shift/c.target,
        "gross_continuous":c.shift/c.cycle,"net_scenario":c.shift/c.cycle*c.availability*c.yield_fraction,
        "minimum_availability":c.target*c.cycle/(c.shift*c.yield_fraction),
        "minimum_total_clamping_N":c.force_cut*c.safety/c.friction,"minimum_jaw_N":c.force_cut*c.safety/(2*c.friction),
        "combined_case_minimum_jaw_N":2*(50+.1*(30+9.81)),"selected_jaw_N":120,
        "offset_limit_mm":root,"integrated_area_mm2":simpson_overlap(root),"area_mm2":pi*4.75**2,
        "q_nominal":overlap_fraction(9.5,9.5,.5),"q_interval_minimum":interval_lower_bound(9.5,9.5),
        "cassette_count":c.cassettes,"wash_effective_seconds":c.wash_slots*c.cycle-c.index,
        "contact_effective_seconds":c.contact_slots*c.cycle-c.index,"dry_effective_seconds":c.dry_slots*c.cycle-c.index,
        "contact_required_seconds":c.contact,"contact_slots_required":ceil((c.contact+c.index)/c.cycle),
        "cassette_away_seconds":(c.cassettes-1)*c.cycle,"cooling_effective_seconds":8*c.cycle-.04,
        "robot_paths_seconds":[travel(hypot(.2,.25)+.04),travel(hypot(.2,.33)+.04),travel(hypot(.4,.08)+.04)],
        "robot_envelope_radius_mm":(hypot(.2,.18)+.12+.05)*1000,
        "smooth_trajectory_peaks":[trajectory_peaks(.2,.25,.3),trajectory_peaks(.2,.33,.3),trajectory_peaks(.2,.25,.28),trajectory_peaks(.4,.08,.31)],
        "angular_gap_mm":9.5*sin(radians(.5)),**sim}
    args.outdir.mkdir(parents=True,exist_ok=True)
    (args.outdir/"system_results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    (args.outdir/"test_log.txt").write_text(stream.getvalue(),encoding="utf-8")
    with (args.outdir/"schedule_first_100.csv").open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.writer(f,delimiter=";"); writer.writerow(["item","resource","start_seconds","end_seconds"]); writer.writerows(events)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if run.wasSuccessful() and sim["sanitation_feasible"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
