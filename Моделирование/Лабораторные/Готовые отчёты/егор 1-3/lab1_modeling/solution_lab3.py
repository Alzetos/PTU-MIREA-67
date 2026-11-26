# -*- coding: utf-8 -*-
"""ЛР3, вариант 1 — метод Монте-Карло: средняя длительность цикла,
доверительный интервал, вероятность превышения норматива, сходимость.
Параметры варианта 1: Оп.1 N(10; 1,5), Оп.2 Tri(4; 6; 12), Оп.3 Exp(5), Tнорм=30."""

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

rng = np.random.default_rng(42)


def simulate_cycle():
    t1 = rng.normal(9.0, 1.2)  # Операция 1: нормальное N(10; 1,5)
    t2 = rng.triangular(4.0, 5.0, 8.0)  # Операция 2: треугольное Tri(4; 6; 12)
    t3 = rng.exponential(7.0)  # Операция 3: экспоненциальное Exp(5)
    return max(t1, 0.0) + max(t2, 0.0) + t3


N = 100
cycles = np.array([simulate_cycle() for _ in range(N)])

mean = cycles.mean()
s = cycles.std(ddof=1)
t_q = stats.t.ppf(0.975, N - 1)
half = t_q * s / np.sqrt(N)
T_norm = 30.0
p_exceed = np.mean(cycles > T_norm)

mean_theory = 9.0 + (4 + 5 + 8) / 3 + 7.0  # E = μ + (a+c+b)/3 + t̄
print("==== ЛР3, вариант 1: метод Монте-Карло ====")
print(f"Число прогонов N = {N}")
print(f"Средняя длительность цикла = {mean:.3f} мин  (теория {mean_theory:.3f})")
print(f"Выборочное СКО s = {s:.3f} мин")
print(
    f"95% доверительный интервал: [{mean - half:.3f}; {mean + half:.3f}]  (± {half:.3f})"
)
print(f"P(цикл > {T_norm:.0f} мин) = {p_exceed:.4f}  (~{p_exceed * 100:.1f} %)")

# --- сходимость: как стабилизируется оценка среднего ---
run_mean = np.cumsum(cycles) / np.arange(1, N + 1)
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].plot(run_mean, color="#1f77b4")
ax[0].axhline(mean, color="#d62728", ls="--", label=f"итог {mean:.2f}")
ax[0].set_xlabel("число прогонов N")
ax[0].set_ylabel("оценка среднего цикла, мин")
ax[0].set_title("Сходимость оценки")
ax[0].grid(True, alpha=0.4)
ax[0].legend()
ax[0].set_ylim(mean - 2, mean + 2)

ax[1].hist(cycles, bins=60, color="#1f77b4", alpha=0.8, edgecolor="white")
ax[1].axvline(mean, color="#d62728", ls="--", label=f"среднее {mean:.2f}")
ax[1].axvline(T_norm, color="#2ca02c", ls="--", label=f"норматив {T_norm:.0f}")
ax[1].set_xlabel("длительность цикла, мин")
ax[1].set_ylabel("частота")
ax[1].set_title("Распределение длительности цикла")
ax[1].grid(True, alpha=0.4)
ax[1].legend()
plt.tight_layout()
plt.savefig("lab3_montecarlo.png", dpi=120)
print("график -> lab3_montecarlo.png")
