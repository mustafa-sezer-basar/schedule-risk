"""Four figures, each one carrying a claim that is hard to make in a table.

Kept deliberately plain: no styling, no colour beyond what separates the
series, and every axis labelled in the unit the reader thinks in - days.

TR:

Dört şekil; her biri tabloda söylemesi zor bir iddiayı taşıyor.

Bilinçli olarak sade tutuldu: biçem yok, serileri ayırmanın ötesinde renk yok,
ve her eksen okuyucunun düşündüğü birimde etiketli; gün.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import case, config, study  # noqa: E402
from .simulate import run  # noqa: E402


def write_all(iterations: int | None = None) -> list[Path]:
    """Regenerate every figure and return the paths written.

    TR: Bütün şekilleri yeniden üret ve yazılan yolları döndür.
    """
    iterations = iterations or config.ITERATIONS
    config.ARTIFACTS.mkdir(parents=True, exist_ok=True)
    return [
        _finish_distribution(iterations),
        _merge_bias(iterations),
        _criticality_versus_sensitivity(iterations),
        _dependence(iterations),
    ]


def _finish_distribution(iterations: int) -> Path:
    """The distribution, with the deterministic date drawn where it falls on it.

    The point of the figure is the position of that line: it is not the middle
    of the distribution, it is on its left flank.

    TR:

    Dağılım; deterministik tarih, üzerine düştüğü yere çizilmiş.

    Şeklin bütün meselesi o çizginin konumu: dağılımın ortasında değil, sol
    yamacında duruyor.
    """
    network = case.network()
    simulation = run(network, iterations, np.random.default_rng(config.SEED))

    figure, axes = plt.subplots(figsize=(8, 4.5))
    axes.hist(simulation.finish, bins=80, color="#c9d4e0", edgecolor="none")

    for value, label, style in (
        (simulation.deterministic_finish, "deterministic (CPM)", "-"),
        (simulation.percentile(50), "P50", "--"),
        (simulation.percentile(80), "P80", "--"),
        (simulation.percentile(95), "P95", ":"),
    ):
        axes.axvline(value, linestyle=style, color="#1b3a5c", linewidth=1.4)
        axes.text(value, axes.get_ylim()[1] * 0.94, f" {label}\n {value:.0f}d", fontsize=8)

    axes.set_xlabel("project finish (days)")
    axes.set_ylabel("simulated projects")
    axes.set_title(
        f"The deterministic date is met in {simulation.probability_of_deterministic * 100:.0f}%"
        " of runs"
    )
    return _save(figure, "finish-distribution.png")


def _merge_bias(iterations: int) -> Path:
    """Parallel paths on the x axis, finish date on the y axis, flat line for CPM.

    TR: Yatay eksende paralel yol sayısı, dikeyde bitiş tarihi, CPM için düz
    çizgi.
    """
    rows = study.merge_bias(iterations)
    paths = [r["paths"] for r in rows]

    figure, axes = plt.subplots(figsize=(7, 4.2))
    axes.plot(
        paths, [r["deterministic"] for r in rows], "-", color="#1b3a5c", label="deterministic"
    )
    axes.plot(paths, [r["mean"] for r in rows], "o-", color="#b4501e", label="simulated mean")
    axes.plot(paths, [r["p80"] for r in rows], "s--", color="#7a1f3d", label="simulated P80")

    axes.set_xlabel("number of identical parallel paths")
    axes.set_ylabel("project finish (days)")
    axes.set_title("No task was lengthened. Only paths were added.")
    axes.legend(frameon=False)
    return _save(figure, "merge-bias.png")


def _criticality_versus_sensitivity(iterations: int) -> Path:
    """Two measures of importance, plotted against each other.

    A tidy diagonal would mean the criticality index is enough. It is not a
    diagonal, and the activities furthest from it are the interesting ones.

    TR:

    İki önem ölçütü, birbirine karşı çizilmiş.

    Düzgün bir köşegen, kritiklik endeksinin yeterli olduğu anlamına gelirdi.
    Köşegen değil; ve ondan en uzak duran faaliyetler ilginç olanlar.
    """
    network = case.network()
    simulation = run(network, iterations, np.random.default_rng(config.SEED))
    path = set(network.critical_path())

    figure, axes = plt.subplots(figsize=(7, 5))
    for i, key in enumerate(network.keys):
        on_path = key in path
        axes.scatter(
            simulation.criticality[i],
            simulation.sensitivity[i],
            s=48,
            color="#b4501e" if on_path else "#1b3a5c",
            marker="o" if on_path else "^",
        )
        axes.annotate(
            key, (simulation.criticality[i], simulation.sensitivity[i]), fontsize=7,
            xytext=(4, 3), textcoords="offset points",
        )

    axes.set_xlabel("criticality index (share of runs on the critical path)")
    axes.set_ylabel("rank correlation of duration with project finish")
    axes.set_title("Filled circles are on the deterministic critical path")
    return _save(figure, "criticality-vs-sensitivity.png")


def _dependence(iterations: int) -> Path:
    """The mean and the P80 moving in opposite directions as correlation rises.

    TR: İlişki arttıkça ortalama ile P80'in zıt yönlere gidişi.
    """
    rows = study.dependence(iterations)
    rho = [r["correlation"] for r in rows]

    figure, axes = plt.subplots(figsize=(7, 4.2))
    axes.plot(rho, [r["mean"] for r in rows], "o-", color="#1b3a5c", label="mean finish")
    axes.plot(rho, [r["p80"] for r in rows], "s--", color="#7a1f3d", label="P80 finish")
    axes.axhline(
        rows[0]["mean"] - rows[0]["bias"], color="#888888", linewidth=1, label="deterministic"
    )

    axes.set_xlabel("correlation between activity durations")
    axes.set_ylabel("project finish (days)")
    axes.set_title("Correlation shrinks the average overrun and widens the tail")
    axes.legend(frameon=False)
    return _save(figure, "dependence.png")


def _save(figure: plt.Figure, name: str) -> Path:
    path = config.ARTIFACTS / name
    figure.tight_layout()
    figure.savefig(path, dpi=140)
    plt.close(figure)
    return path
