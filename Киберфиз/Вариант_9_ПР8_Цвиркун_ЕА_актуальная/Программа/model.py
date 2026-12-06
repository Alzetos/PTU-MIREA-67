"""Модель ДПТ с постоянными магнитами. Относительные единицы."""
from dataclasses import dataclass
import math
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import minimize_scalar


@dataclass(frozen=True)
class Parameters:
    ta: float = 0.02
    tm: float = 0.31
    load: float = 0.81
    load_time: float = 6.0
    voltage_time: float = 2.0
    end_time: float = 12.0
    nominal_current: float = 0.81

    def validate(self):
        for value in self.__dict__.values():
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError('Все параметры должны быть конечными числами.')
        if not (0.005 <= self.ta <= 0.2 and 0.1 <= self.tm <= 2):
            raise ValueError('Допустимо: Тя от 0,005 до 0,2 с; Тм от 0,1 до 2 с.')
        if not (0 <= self.load <= 0.95):
            raise ValueError('Момент нагрузки должен быть от 0 до 0,95.')
        if not (0 <= self.voltage_time < self.load_time < self.end_time <= 60):
            raise ValueError('Нужно: 0 ≤ время пуска < время нагрузки < конец ≤ 60 с.')
        if self.end_time - self.load_time < 5*self.tm:
            raise ValueError('После подачи нагрузки оставьте не менее 5 Тм для установления режима.')
        if not (0.1 <= self.nominal_current <= 1):
            raise ValueError('Предел тока должен быть от 0,1 до 1.')


def simulate(p=Parameters(), limited=False, samples=2401):
    """Разрывы нагрузки/сопротивления разделяют интервалы интегрирования.

    Четыре секции реостата выводятся по скорости. При i=Ilim
    условие omega >= 1-a_next*Ilim даёт di/dt <= 0 после переключения.
    Индуктивность и Тя остаются постоянными при изменении сопротивления.
    """
    p.validate()
    a0 = max(1.0, 1/p.nominal_current)
    levels = np.linspace(a0, 1.0, 5) if limited and a0 > 1 else np.array([1.0])
    segments, switches = [], []
    y = np.array([0.0, 0.0])  # ток, скорость
    start = p.voltage_time
    stage = 0
    boundaries = [p.load_time, p.end_time]
    for boundary in boundaries:
        load = 0.0 if start < p.load_time else p.load
        while start < boundary - 1e-12:
            a = float(levels[stage])
            threshold = 1-float(levels[stage+1])*p.nominal_current if stage+1 < len(levels) else None
            if threshold is not None and y[1] >= threshold-1e-12:
                stage += 1
                switches.append({'time': start, 'a': float(levels[stage]), 'omega': float(y[1])})
                continue
            def rhs(t, state):
                current, speed = state
                return [(1-a*current-speed)/p.ta, (current-load)/p.tm]
            def event(t, state):
                return state[1]-threshold
            event.terminal = True
            event.direction = 1
            sol = solve_ivp(rhs, (start, boundary), y, rtol=2e-10, atol=1e-12,
                            dense_output=True, max_step=min(p.ta/3, p.tm/30),
                            events=event if threshold is not None else None)
            if not sol.success:
                raise RuntimeError(sol.message)
            finish = float(sol.t[-1])
            segments.append((start, finish, a, sol.sol))
            y = sol.y[:, -1]
            start = finish
            if threshold is not None and len(sol.t_events[0]):
                stage += 1
                switches.append({'time': start, 'a': float(levels[stage]), 'omega': float(y[1])})
    # Include switch times and each solver step via a dense, deterministic output grid.
    times = np.unique(np.r_[np.linspace(0, p.end_time, samples),
                              p.voltage_time, p.load_time,
                              [s['time'] for s in switches]])
    values = np.zeros((2, len(times)))
    resistance = np.ones(len(times))
    for begin, end, a, fn in segments:
        mask = (times >= begin-1e-12) & (times <= end+1e-12)
        values[:, mask] = fn(times[mask])
        resistance[mask] = a
    peaks = []
    for begin, end, a, fn in segments:
        stop = min(end, p.load_time)
        if begin >= p.load_time or stop <= begin:
            continue
        optimum = minimize_scalar(lambda t: -float(fn(t)[0]), bounds=(begin, stop),
                                  method='bounded', options={'xatol': 1e-12})
        peaks.extend((float(fn(t)[0]), float(t)) for t in (begin, stop, optimum.x))
    peak_current, peak_time = max(peaks)
    return {'t': times.tolist(), 'current': values[0].tolist(),
            'speed': values[1].tolist(), 'a': resistance.tolist(),
            'switches': switches,
            'metrics': {'startup_peak': peak_current,
                        'peak_time': peak_time,
                        'final_current': float(y[0]), 'final_speed': float(y[1]),
                        'expected_current': p.load, 'expected_speed': 1-float(levels[stage])*p.load,
                        'resistor_removed': stage == len(levels)-1}}


def study(p=Parameters()):
    from dataclasses import replace
    loads = [0.20, 0.40, 0.60, 0.81]
    modes = []
    for load in loads:
        run = simulate(replace(p, load=load), samples=1201)
        modes.append({'load': load, 'run': run})
    return {'parameters': p.__dict__, 'baseline': simulate(p),
            'limited': simulate(p, True), 'modes': modes}
