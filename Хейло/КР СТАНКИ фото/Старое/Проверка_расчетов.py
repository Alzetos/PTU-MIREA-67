"""Независимые проверки контрольной ОКТО 1, вариант 05. Python 3 + scipy.
Все проектные времена и допуски явно заданы ниже. Измерений оборудования нет.
"""
from math import pi, acos, sqrt, ceil, hypot
from fractions import Fraction
import json
from pathlib import Path
from scipy.optimize import brentq
from scipy.integrate import quad
D=9.5; r=D/2; N=15000; shift=8*3600
T=shift/N
stages=[.24,.48,.28,.60]; cycle=sum(stages)
f=.5; Fres=50; safety=2; jaw=120

def overlap(d,r1,r2):
    if d >= r1+r2:return 0.
    if d <= abs(r1-r2):return pi*min(r1,r2)**2
    return r1*r1*acos((d*d+r1*r1-r2*r2)/(2*d*r1))+r2*r2*acos((d*d+r2*r2-r1*r1)/(2*d*r2))-.5*sqrt((-d+r1+r2)*(d+r1-r2)*(d-r1+r2)*(d+r1+r2))

def equal_area(d):return 2*r*r*acos(d/(2*r))-.5*d*sqrt(4*r*r-d*d)
root=brentq(lambda d:equal_area(d)/pi/r/r-.9,0,D,xtol=1e-13)
lo,hi=0.,D
for _ in range(100):
    mid=(lo+hi)/2
    if equal_area(mid)/(pi*r*r)>.9:lo=mid
    else:hi=mid
bisection=(lo+hi)/2
integral=2*quad(lambda x:2*sqrt(r*r-x*x),root/2,r,epsabs=1e-10)[0]
unequal=overlap(.5,4.7,4.8)/(pi*4.8**2)
def travel(L,v=1.,a=10.):
 return 2*sqrt(L/a) if L<=v*v/a else L/v+v/a
# Проверка дискретного плана всех 18000 изделий, без скрытых конфликтов.
intervals=[]
for k in range(int(shift/cycle)):
 t=k*cycle
 intervals.append([(t,t+.24),(t+.24,t+.72),(t+.72,t+1.),(t+1.,t+1.60)])
assert all(abs(x[-1][1]-(i+1)*cycle)<1e-8 for i,x in enumerate(intervals))
assert all(intervals[i][-1][1] <= intervals[i+1][0][0]+1e-9 for i in range(len(intervals)-1))
# Возврат робота 0,22 с выполняется одновременно со сканированием следующей пары.
assert travel(.12)<=.24
Kmin=ceil(64/cycle)+1; K=42
sanitary=(K-1)*cycle
cassette_idle=[(i+K)*cycle-(i*cycle+cycle) for i in range(84)]
assert min(cassette_idle)>=64-1e-9
assert 10*cycle>=13.2
shuttle=2*(.64/1.5+1.5/15)+.10+.10
assert shuttle<=1.30<cycle
assert ceil(3/cycle)+ceil(60/cycle)+ceil(1/cycle)+1==42
assert ceil(.4/cycle)+ceil(.8/cycle)+ceil(12/cycle)==10
assert abs(root-bisection)<1e-11
assert abs(integral-equal_area(root))<1e-8
assert Fraction(shift,N)==Fraction(48,25)
assert 2*f*(Fres*safety/(2*f))==Fres*safety
assert unequal>=.9
assert all(x<=.5 for x in [.1+.2+.1+.05+.05])
checks={
 'variant':5,'shift_seconds':shift,'required_output':N,'required_takt_seconds':T,
 'selected_cycle_seconds':cycle,'stage_seconds':stages,'cycle_reserve_seconds':T-cycle,
 'gross_capacity':int(shift/cycle),'availability_assumed':.9,'good_fraction_assumed':.98,
 'net_capacity_at_assumptions':shift/cycle*.9*.98,'required_availability_at_yield98':N*cycle/(shift*.98),
 'minimum_jaw_force_N':Fres*safety/(2*f),'selected_jaw_force_N':jaw,
 'one_gripper_total_normal_force_N':2*jaw,'selected_friction_capacity_N':2*f*jaw,
 'actual_force_safety_ratio':2*f*jaw/Fres,'f_min_for_K2':Fres*safety/(2*jaw),
 'D_mm':D,'cut_area_mm2':pi*r*r,'overlap_limit_area_mm2':.9*pi*r*r,
 'offset_limit_brent_mm':root,'offset_limit_bisection_mm':bisection,
 'offset_limit_small_shift_approx_mm':.1*pi*D/4,
 'overlap_integral_mm2':integral,'offset_selected_mm':.5,
 'equal_overlap_at_selected':equal_area(.5)/(pi*r*r),'unequal_9_4_9_6_overlap':unequal,
 'per_robot_equal_axis_bound_mm':root/(2*sqrt(2)),
 'transfers_min_seconds':[travel(.19),travel(.142),travel(.12)],
 'grip_contact_pressure_MPa':jaw/120.,'tool_and_payload_kg':1.2,
 'cassette_cycle_away_seconds':sanitary,'cassette_total_sanitary_time_seconds':64,
 'cassette_minimum_count':Kmin,'cassette_selected_count':K,
 'finishing_residence_seconds':16.,'finishing_required_seconds':13.2,
 'shuttle_round_trip_seconds':shuttle,'sanitation_discrete_positions':42,'finishing_discrete_positions':10,
 'max_complete_cycles_discrete':len(intervals),'status':'Все численные проверки пройдены'
}
p=Path(__file__).with_name('calculation_results.json');p.write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(checks,ensure_ascii=False,indent=2))
