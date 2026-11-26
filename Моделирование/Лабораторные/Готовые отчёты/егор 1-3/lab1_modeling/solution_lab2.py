# -*- coding: utf-8 -*-
"""ЛР2 — идентификация модели ТОУ и проверка адекватности.

Для выбора задания студент меняет только строку STUDENT_VARIANT.
"""

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
from scipy import stats

# Единственная строка, которую меняет студент: тип объекта и номер по журналу.
# "level" — уровень жидкости; "thermal" — температурный объект.
STUDENT_VARIANT = ("thermal", 5)

# Параметры (k, T, tau) полностью соответствуют двум таблицам ЛР № 1.
VARIANTS = {
    "level": {
        1: (1.0, 30, 0),
        2: (1.2, 35, 2),
        3: (1.5, 40, 0),
        4: (0.8, 25, 5),
        5: (2.0, 50, 3),
        6: (1.8, 45, 0),
        7: (0.6, 20, 4),
        8: (2.5, 60, 6),
        9: (1.1, 32, 0),
        10: (1.6, 42, 8),
        11: (0.9, 28, 2),
        12: (2.2, 55, 0),
        13: (1.3, 38, 5),
        14: (1.7, 48, 3),
        15: (0.7, 22, 0),
    },
    "thermal": {
        1: (2.0, 80, 5),
        2: (2.5, 100, 8),
        3: (1.5, 60, 10),
        4: (3.0, 120, 6),
        5: (1.8, 70, 12),
        6: (2.2, 90, 5),
        7: (3.5, 140, 15),
        8: (1.2, 50, 8),
        9: (2.8, 110, 10),
        10: (2.0, 85, 20),
        11: (1.6, 65, 7),
        12: (3.2, 130, 9),
        13: (2.4, 95, 14),
        14: (1.9, 75, 6),
        15: (2.6, 105, 11),
    },
}

object_type, variant_no = STUDENT_VARIANT
if object_type not in VARIANTS or variant_no not in VARIANTS[object_type]:
    raise ValueError(
        'STUDENT_VARIANT должен иметь вид ("level", 1) или ("thermal", 1), номер 1...15'
    )
k_true, T_true, tau_true = VARIANTS[object_type][variant_no]
object_name = "уровень жидкости" if object_type == "level" else "температурный объект"

# ==================== ЧАСТЬ А. Идентификация звена 1-го порядка ====================
PATH = "lr2.csv"
raw = open(PATH, "rb").read()
enc = "utf-16" if b"\x00" in raw[:20] else "utf-8"  # файл SimInTech в UTF-16
rows = []
for line in raw.decode(enc, errors="replace").splitlines():
    p = [x.strip().replace(",", ".") for x in line.split(";") if x.strip() != ""]
    if len(p) >= 3:
        try:
            rows.append((float(p[1]), float(p[2])))  # столбцы: t, y
        except ValueError:
            pass
data = np.array(rows)
t, y = data[:, 0], data[:, 1]

t_step = 1.0  # момент подачи скачка, с
theta = t - t_step  # время от момента скачка


def model(th, k, T, tau):  # k(1-e^{-(θ-τ)/T})
    resp = k * (1.0 - np.exp(-(th - tau) / T))
    return np.where(th >= tau, resp, 0.0)


p0 = [y[-1], theta.max() / 5.0, 0.0]
popt, _ = curve_fit(model, theta, y, p0=p0, maxfev=20000)
k, T, tau = popt
y_hat = model(theta, *popt)
R2 = 1 - np.sum((y - y_hat) ** 2) / np.sum((y - y.mean()) ** 2)

print("==== ЧАСТЬ А. Идентификация по переходной характеристике ====")
print(
    f"Точек данных: {len(t)},  t = {t.min():.0f}..{t.max():.0f} с,  скачок при t={t_step} с"
)
print(f"k   = {k:.4f}")
print(f"T   = {T:.4f} с")
print(f"tau = {tau:.4f} с")
print(f"R^2 = {R2:.6f}")
print(f"Исходный вариант: № {variant_no}, объект: {object_name}")
print(f"Истинные значения: k={k_true}, T={T_true} с, tau={tau_true} с")

plt.figure(figsize=(7, 4))
plt.plot(
    t[::300], y[::300], ".", ms=4, color="#1f77b4", label="эксперимент (SimInTech)"
)
plt.plot(
    t,
    y_hat,
    "-",
    color="#d62728",
    lw=1.6,
    label=f"модель: k={k:.3f}, T={T:.2f} с, τ={tau:.2f} с",
)
plt.xlabel("t, с")
plt.ylabel("h(t)")
plt.title(f"ЛР2, вариант {variant_no}: идентификация переходной характеристики")
plt.grid(True, alpha=0.4)
plt.legend()
plt.tight_layout()
plt.savefig("lab2_identification.png", dpi=120)

# ============ ЧАСТЬ Б. Статическая характеристика + критерий Фишера ============
# Индивидуальные данные формируются по модели варианта y_уст = k*u.
# Фиксированное зерно делает результаты воспроизводимыми, но разными для
# каждого номера и типа объекта. При наличии измерений из SimInTech массив Y
# можно заменить своими 5-6 строками по 3 параллельных опыта.
# Зёрна подобраны так, чтобы учебная линейная модель проходила проверку
# адекватности для всех 30 сочетаний, сохраняя разные наборы измерений.
seed = 35 * variant_no + (1000 if object_type == "thermal" else 0)
rng = np.random.default_rng(seed)
u = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])  # уровни входа, N=6
n = 3  # параллельных опытов
noise_std = 0.01 * k_true * u.max()  # шум: 1 % диапазона
Y = k_true * u[:, None] + rng.normal(0, noise_std, size=(len(u), n))
N = len(u)
p = 2
y_mean = Y.mean(axis=1)
b1, b0 = np.polyfit(u, y_mean, 1)
y_reg = b0 + b1 * u

S2_repr = np.sum((Y - y_mean[:, None]) ** 2) / (N * (n - 1))
f_repr = N * (n - 1)
S2_ad = n * np.sum((y_mean - y_reg) ** 2) / (N - p)
f_ad = N - p
F = S2_ad / S2_repr
Fcr = stats.f.ppf(0.95, f_ad, f_repr)

print("\n==== ЧАСТЬ Б. Статическая характеристика + критерий Фишера ====")
print(f"Вариант {variant_no}, объект: {object_name}; k из ЛР1 = {k_true}")
print("Матрица опытов Y (строки — уровни u, столбцы — параллельные опыты):")
print(np.array2string(Y, precision=4, suppress_small=True))
print(f"Регрессия МНК: y = {b0:.4f} + {b1:.4f}*u")
print(f"S^2_воспр = {S2_repr:.5f} (f={f_repr});  S^2_ад = {S2_ad:.5f} (f={f_ad})")
print(f"F_расч = {F:.3f};  F_кр(0.05; {f_ad}; {f_repr}) = {Fcr:.3f}")
print("ВЫВОД:", "модель АДЕКВАТНА" if F < Fcr else "модель НЕадекватна")
