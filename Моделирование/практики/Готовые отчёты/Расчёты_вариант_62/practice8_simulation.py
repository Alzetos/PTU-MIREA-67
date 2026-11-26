#!/usr/bin/env python3
"""Практическая работа №8: имитационная оптимизация M/M/c/B.

Буфер B содержит только ожидающие детали; детали, находящиеся на обработке,
в его вместимость не входят. Один прогон завершается в момент H: детали,
обработка которых закончится после H, в выпуск этого прогона не включаются.
"""

from __future__ import annotations

import argparse
import csv
import heapq
import math
import random
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean, stdev
from typing import Iterable


CHANNELS = (2, 3, 4)
BUFFERS = (2, 4, 6, 8)
HORIZON_HOURS = 8.0


@dataclass(frozen=True)
class RunResult:
    arrivals: int
    completed: int
    rejected: int
    mean_wait: float
    reject_probability: float
    throughput: float
    utilization: float


@dataclass(frozen=True)
class SummaryResult:
    channels: int
    buffer: int
    mean_wait: float
    reject_probability: float
    throughput: float
    utilization: float
    wait_sd: float
    reject_sd: float
    throughput_sd: float
    utilization_sd: float
    cost: int
    admissible: bool


def exponential(rng: random.Random, rate: float) -> float:
    """Сгенерировать экспоненциальный интервал по формуле -ln(r)/rate."""
    r = rng.random()
    while r == 0.0:
        r = rng.random()
    return -math.log(r) / rate


def simulate_run(
    arrival_rate: float,
    service_rate: float,
    horizon: float,
    channels: int,
    buffer_capacity: int,
    rng: random.Random,
) -> RunResult:
    """Выполнить один событийный прогон системы с ограниченной очередью."""
    # Элементы календаря завершений: (время, номер события, ожидание детали).
    completions: list[tuple[float, int, float]] = []
    queue: deque[float] = deque()
    event_id = 0
    busy_channels = 0
    busy_time = 0.0
    wait_sum = 0.0
    arrivals = completed = rejected = 0

    next_arrival = exponential(rng, arrival_rate)

    while True:
        next_completion = completions[0][0] if completions else math.inf

        if next_arrival <= next_completion and next_arrival <= horizon:
            now = next_arrival
            arrivals += 1
            next_arrival = now + exponential(rng, arrival_rate)

            if busy_channels < channels:
                busy_channels += 1
                service_time = exponential(rng, service_rate)
                finish = now + service_time
                busy_time += max(0.0, min(finish, horizon) - now)
                event_id += 1
                heapq.heappush(completions, (finish, event_id, 0.0))
            elif len(queue) < buffer_capacity:
                queue.append(now)
            else:
                rejected += 1

        elif next_completion <= horizon:
            now, _, completed_wait = heapq.heappop(completions)
            completed += 1
            wait_sum += completed_wait

            if queue:
                queued_at = queue.popleft()
                wait = now - queued_at
                service_time = exponential(rng, service_rate)
                finish = now + service_time
                busy_time += max(0.0, min(finish, horizon) - now)
                event_id += 1
                heapq.heappush(completions, (finish, event_id, wait))
            else:
                busy_channels -= 1
        else:
            break

    return RunResult(
        arrivals=arrivals,
        completed=completed,
        rejected=rejected,
        mean_wait=wait_sum / completed if completed else 0.0,
        reject_probability=rejected / arrivals if arrivals else 0.0,
        throughput=completed / horizon,
        utilization=busy_time / (channels * horizon),
    )


def sample_sd(values: list[float]) -> float:
    return stdev(values) if len(values) > 1 else 0.0


def summarize(
    channels: int,
    buffer: int,
    runs: list[RunResult],
    arrival_rate: float,
) -> SummaryResult:
    waits = [x.mean_wait for x in runs]
    rejects = [x.reject_probability for x in runs]
    throughputs = [x.throughput for x in runs]
    utilizations = [x.utilization for x in runs]

    mean_wait = fmean(waits)
    reject_probability = fmean(rejects)
    throughput = fmean(throughputs)
    utilization = fmean(utilizations)
    admissible = (
        mean_wait <= 0.25
        and reject_probability <= 0.02
        and throughput >= 0.95 * arrival_rate
    )

    return SummaryResult(
        channels=channels,
        buffer=buffer,
        mean_wait=mean_wait,
        reject_probability=reject_probability,
        throughput=throughput,
        utilization=utilization,
        wait_sd=sample_sd(waits),
        reject_sd=sample_sd(rejects),
        throughput_sd=sample_sd(throughputs),
        utilization_sd=sample_sd(utilizations),
        cost=100 * channels + 10 * buffer,
        admissible=admissible,
    )


def write_csv(path: Path, headers: list[str], rows: Iterable[Iterable[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(headers)
        writer.writerows(rows)


def svg_chart(
    path: Path,
    summaries: list[SummaryResult],
    value_name: str,
    title: str,
    y_label: str,
    threshold: float | None = None,
) -> None:
    """Построить простой линейный SVG-график без внешних библиотек."""
    width, height = 960, 600
    left, right, top, bottom = 105, 45, 70, 90
    plot_w, plot_h = width - left - right, height - top - bottom
    colors = {2: "#1f77b4", 3: "#d62728", 4: "#2ca02c"}
    values = [float(getattr(x, value_name)) for x in summaries]
    if threshold is not None:
        values.append(threshold)
    ymax = max(values) if values else 1.0
    ymax = max(ymax * 1.12, 0.01)

    def sx(buffer: int) -> float:
        return left + (buffer - min(BUFFERS)) / (max(BUFFERS) - min(BUFFERS)) * plot_w

    def sy(value: float) -> float:
        return top + plot_h - value / ymax * plot_h

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width/2}" y="35" text-anchor="middle" font-family="Arial" font-size="22" font-weight="bold">{title}</text>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="black"/>',
        f'<line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="black"/>',
    ]

    for i in range(6):
        value = ymax * i / 5
        y = sy(value)
        parts.append(f'<line x1="{left}" y1="{y:.2f}" x2="{left+plot_w}" y2="{y:.2f}" stroke="#dddddd"/>')
        parts.append(f'<text x="{left-12}" y="{y+5:.2f}" text-anchor="end" font-family="Arial" font-size="14">{value:.3f}</text>')

    for buffer in BUFFERS:
        x = sx(buffer)
        parts.append(f'<line x1="{x:.2f}" y1="{top+plot_h}" x2="{x:.2f}" y2="{top+plot_h+6}" stroke="black"/>')
        parts.append(f'<text x="{x:.2f}" y="{top+plot_h+28}" text-anchor="middle" font-family="Arial" font-size="15">{buffer}</text>')

    if threshold is not None:
        y = sy(threshold)
        parts.append(f'<line x1="{left}" y1="{y:.2f}" x2="{left+plot_w}" y2="{y:.2f}" stroke="#555" stroke-dasharray="8 6"/>')
        parts.append(f'<text x="{left+plot_w-5}" y="{y-8:.2f}" text-anchor="end" font-family="Arial" font-size="13">ограничение {threshold:g}</text>')

    legend_x = left + 20
    for index, channels in enumerate(CHANNELS):
        points = sorted(
            ((x.buffer, float(getattr(x, value_name))) for x in summaries if x.channels == channels),
            key=lambda item: item[0],
        )
        encoded = " ".join(f"{sx(b):.2f},{sy(v):.2f}" for b, v in points)
        color = colors[channels]
        parts.append(f'<polyline points="{encoded}" fill="none" stroke="{color}" stroke-width="3"/>')
        for b, v in points:
            parts.append(f'<circle cx="{sx(b):.2f}" cy="{sy(v):.2f}" r="5" fill="{color}"/>')
        lx = legend_x + index * 145
        parts.append(f'<line x1="{lx}" y1="{height-32}" x2="{lx+30}" y2="{height-32}" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<text x="{lx+38}" y="{height-27}" font-family="Arial" font-size="15">c = {channels}</text>')

    parts.extend(
        [
            f'<text x="{left+plot_w/2}" y="{height-55}" text-anchor="middle" font-family="Arial" font-size="17">Вместимость буфера B, деталей</text>',
            f'<text x="25" y="{top+plot_h/2}" text-anchor="middle" transform="rotate(-90 25 {top+plot_h/2})" font-family="Arial" font-size="17">{y_label}</text>',
            "</svg>",
        ]
    )
    path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Имитационная оптимизация числа каналов и буфера")
    parser.add_argument("N", type=int, nargs="?", default=62, help="номер варианта, по умолчанию 62")
    parser.add_argument("--seed", type=int, default=20260928, help="базовое зерно генератора")
    parser.add_argument("--output", type=Path, help="каталог результатов")
    args = parser.parse_args()

    if args.N < 0:
        parser.error("N должен быть неотрицательным целым числом")

    arrival_rate = 10.0 + 0.05 * args.N
    service_rate = 6.0 + 0.02 * args.N
    run_count = 20 + args.N % 11
    output = args.output or Path(__file__).resolve().parent / f"результаты_ПР8_N{args.N}"
    output.mkdir(parents=True, exist_ok=True)

    per_run_rows: list[list[object]] = []
    summaries: list[SummaryResult] = []

    for channels in CHANNELS:
        for buffer in BUFFERS:
            runs: list[RunResult] = []
            for run_index in range(1, run_count + 1):
                seed = args.seed + args.N * 1_000_000 + channels * 10_000 + buffer * 100 + run_index
                result = simulate_run(
                    arrival_rate,
                    service_rate,
                    HORIZON_HOURS,
                    channels,
                    buffer,
                    random.Random(seed),
                )
                runs.append(result)
                per_run_rows.append(
                    [
                        channels,
                        buffer,
                        run_index,
                        seed,
                        result.arrivals,
                        result.completed,
                        result.rejected,
                        f"{result.mean_wait:.6f}",
                        f"{result.reject_probability:.6f}",
                        f"{result.throughput:.6f}",
                        f"{result.utilization:.6f}",
                    ]
                )
            summaries.append(summarize(channels, buffer, runs, arrival_rate))

    write_csv(
        output / "all_runs.csv",
        ["c", "B", "прогон", "seed", "n_пост", "n_обсл", "n_отк", "Wq", "P_отк", "q_вып", "rho"],
        per_run_rows,
    )

    write_csv(
        output / "summary.csv",
        ["c", "B", "Wq_ср", "P_отк_ср", "q_вып_ср", "rho_ср", "SD_Wq", "SD_P_отк", "SD_q_вып", "SD_rho", "стоимость", "допустима"],
        (
            [
                x.channels,
                x.buffer,
                f"{x.mean_wait:.6f}",
                f"{x.reject_probability:.6f}",
                f"{x.throughput:.6f}",
                f"{x.utilization:.6f}",
                f"{x.wait_sd:.6f}",
                f"{x.reject_sd:.6f}",
                f"{x.throughput_sd:.6f}",
                f"{x.utilization_sd:.6f}",
                x.cost,
                "да" if x.admissible else "нет",
            ]
            for x in summaries
        ),
    )

    admissible = [x for x in summaries if x.admissible]
    best = min(admissible, key=lambda x: (x.cost, x.mean_wait)) if admissible else None

    svg_chart(
        output / "mean_wait.svg",
        summaries,
        "mean_wait",
        "Среднее время ожидания",
        "Wq, ч",
        threshold=0.25,
    )
    svg_chart(
        output / "reject_probability.svg",
        summaries,
        "reject_probability",
        "Вероятность отказа из-за заполненного буфера",
        "Pотк",
        threshold=0.02,
    )

    report_lines = [
        f"Вариант N = {args.N}",
        f"lambda = {arrival_rate:.6f} деталей/ч",
        f"mu = {service_rate:.6f} деталей/ч на канал",
        f"H = {HORIZON_HOURS:g} ч",
        f"R = {run_count}",
        f"Базовое зерно = {args.seed}",
        "",
        "Допустимые конфигурации:",
    ]
    if admissible:
        for x in sorted(admissible, key=lambda item: (item.cost, item.mean_wait)):
            report_lines.append(
                f"c={x.channels}, B={x.buffer}: Wq={x.mean_wait:.6f}, "
                f"Pотк={x.reject_probability:.6f}, qвып={x.throughput:.6f}, "
                f"rho={x.utilization:.6f}, C={x.cost}"
            )
        assert best is not None
        report_lines.extend(
            [
                "",
                f"Выбранная конфигурация: c={best.channels}, B={best.buffer}, C={best.cost}.",
                "Она имеет минимальную стоимость среди допустимых вариантов; "
                "при равной стоимости использовано меньшее среднее время ожидания.",
            ]
        )
    else:
        report_lines.append("По результатам данной серии прогонов допустимых конфигураций нет.")

    (output / "result.txt").write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    print("\n".join(report_lines))
    print(f"\nРезультаты сохранены в: {output}")


if __name__ == "__main__":
    main()
