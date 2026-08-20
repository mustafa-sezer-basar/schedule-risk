"""Shared fixtures, and the one line that lets ``pytest`` run from a clean clone.

TR: Paylaşılan test verileri, ve temiz bir kopyada ``pytest``'in çalışmasını
sağlayan tek satır.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from schedrisk.network import Activity, Network  # noqa: E402

ITERATIONS = 4000
"""Enough for the assertions here, small enough that the suite stays quick.

Every test that depends on a simulated quantity states a tolerance wide enough
for this count; a test that only passes at forty thousand runs is a test that
will fail on someone else's machine one day.

TR:

Buradaki iddialar için yeterli, paketin hızlı kalması için yeterince küçük.

Simüle bir niceliğe dayanan her test, bu sayıya yetecek genişlikte bir tolerans
belirtiyor; yalnızca kırk bin koşuda geçen bir test, bir gün başkasının
makinesinde düşecek bir testtir.
"""


@pytest.fixture
def chain() -> Network:
    """Three activities in a line. Every date is computable by hand.

    TR: Arka arkaya üç faaliyet. Her tarih elle hesaplanabilir.
    """
    return Network(
        [
            Activity("a", "A", 2, 2, 2),
            Activity("b", "B", 3, 3, 3, ("a",)),
            Activity("c", "C", 5, 5, 5, ("b",)),
        ]
    )


@pytest.fixture
def diamond() -> Network:
    """One split, two branches of unequal length, one merge.

    The short branch has float; the long one does not. This is the smallest
    network in which the words "critical path" mean anything.

    TR:

    Bir ayrım, eşit olmayan uzunlukta iki dal, bir birleşme.

    Kısa dalın bolluğu var, uzun dalın yok. "Kritik yol" sözünün bir anlam
    taşıdığı en küçük ağ bu.
    """
    return Network(
        [
            Activity("start", "Start", 1, 1, 1),
            Activity("long", "Long branch", 10, 10, 10, ("start",)),
            Activity("short", "Short branch", 4, 4, 4, ("start",)),
            Activity("end", "End", 2, 2, 2, ("long", "short")),
        ]
    )


@pytest.fixture
def uncertain() -> Network:
    """Two parallel activities with identical spread, merging at a milestone.

    TR: Yayılımları birebir aynı, bir kilometre taşında birleşen iki paralel
    faaliyet.
    """
    return Network(
        [
            Activity("left", "Left", 5, 10, 30),
            Activity("right", "Right", 5, 10, 30),
            Activity("merge", "Merge", 0, 0, 0, ("left", "right")),
        ]
    )


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(9091)
