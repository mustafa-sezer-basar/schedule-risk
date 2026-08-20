"""Running the network many times and asking three different questions of it.

The three questions matter more than the simulation does, because they do not
agree with each other:

* **When does the project finish?** A distribution, not a date.
* **Which activities were on the critical path?** In simulation this is a
  frequency, not a yes or no - the criticality index.
* **Which activities moved the finish date?** The rank correlation between an
  activity's own duration and the project's finish, over the runs.

A deterministic schedule answers the first with a single number and the second
with a single path, and never asks the third at all. Most of the findings in
this project are disagreements between the three answers.

TR:

Ağı defalarca koşturmak ve ona üç farklı soru sormak.

Üç soru, simülasyonun kendisinden önemli; çünkü birbirleriyle uyuşmuyorlar:

* **Proje ne zaman biter?** Bir tarih değil, bir dağılım.
* **Hangi faaliyetler kritik yoldaydı?** Simülasyonda bu evet-hayır değil bir
  sıklık; kritiklik endeksi.
* **Bitiş tarihini hangi faaliyetler oynattı?** Bir faaliyetin kendi süresi ile
  projenin bitişi arasındaki, koşular boyunca ölçülen sıra ilişkisi.

Deterministik bir takvim birinciyi tek bir sayıyla, ikinciyi tek bir yolla
cevaplıyor; üçüncüyü ise hiç sormuyor. Bu projedeki bulguların çoğu, bu üç
cevabın birbiriyle çeliştiği yerler.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats

from .durations import sample
from .network import Network


@dataclass(frozen=True)
class Simulation:
    """Everything one Monte Carlo run produced, kept together.

    TR: Tek bir Monte Carlo koşusunun ürettiği her şey, bir arada.
    """

    network: Network
    durations: np.ndarray
    finish: np.ndarray
    criticality: np.ndarray
    sensitivity: np.ndarray
    correlation: float

    @property
    def deterministic_finish(self) -> float:
        """The date a Gantt chart would print, for comparison.

        TR: Karşılaştırma için, bir Gantt aracının basacağı tarih.
        """
        return float(self.network.deterministic().finish[0])

    def percentile(self, q: float) -> float:
        """The finish date that is met in ``q`` percent of the runs.

        TR: Koşuların yüzde ``q``'sinde tutulan bitiş tarihi.
        """
        return float(np.percentile(self.finish, q))

    @property
    def probability_of_deterministic(self) -> float:
        """Share of runs that finished on or before the deterministic date.

        This single number is the project's opening argument. A schedule
        presented as a commitment ought to have a high value here; the
        deterministic date usually does not.

        TR:

        Deterministik tarihte ya da öncesinde biten koşuların oranı.

        Projenin açılış argümanı bu tek sayı. Taahhüt olarak sunulan bir
        takvimin burada yüksek bir değeri olması gerekir; deterministik tarihin
        genellikle yoktur.
        """
        return float((self.finish <= self.deterministic_finish).mean())

    def ranked(self, values: np.ndarray, top: int = 5) -> list[tuple[str, float]]:
        """The ``top`` activities by some per-activity measure, descending.

        TR: Faaliyet başına bir ölçüte göre en yüksek ``top`` faaliyet, azalan.
        """
        order = np.argsort(-values)[:top]
        return [(self.network.keys[i], float(values[i])) for i in order]


def run(
    network: Network,
    iterations: int,
    rng: np.random.Generator,
    correlation: float = 0.0,
) -> Simulation:
    """Sample durations, push them through both passes, measure all three.

    TR: Süreleri örnekle, iki geçişten geçir, üç ölçütü birden hesapla.
    """
    durations = sample(network, iterations, rng, correlation)
    result = network.run(durations)

    criticality = result.critical.mean(axis=0)
    sensitivity = _rank_correlation(durations, result.finish)

    return Simulation(
        network=network,
        durations=durations,
        finish=result.finish,
        criticality=criticality,
        sensitivity=sensitivity,
        correlation=correlation,
    )


def _rank_correlation(durations: np.ndarray, finish: np.ndarray) -> np.ndarray:
    """Spearman correlation of every activity's duration with the finish date.

    Ranks are used rather than raw values because the relationship is monotone
    but not linear: an activity only pushes the finish date when it happens to
    be on the critical path of that particular run, so the effect switches on
    partway up its own range.

    An activity with no variance has an undefined correlation; it is reported
    as zero, which is also the honest answer - a task that cannot vary cannot
    move anything.

    TR:

    Her faaliyetin süresi ile bitiş tarihi arasındaki Spearman ilişkisi.

    Ham değerler yerine sıralar kullanılıyor, çünkü ilişki monoton ama doğrusal
    değil: bir faaliyet ancak o koşunun kritik yolunda bulunduğunda bitişi
    itiyor; yani etki, kendi aralığının bir yerinde devreye giriyor.

    Değişkenliği olmayan bir faaliyetin ilişkisi tanımsız; sıfır olarak
    raporlanıyor, ki dürüst cevap da bu; değişemeyen bir görev hiçbir şeyi
    oynatamaz.
    """
    finish_ranks = stats.rankdata(finish)
    finish_ranks = finish_ranks - finish_ranks.mean()
    finish_norm = np.sqrt((finish_ranks**2).sum())

    duration_ranks = np.apply_along_axis(stats.rankdata, 0, durations)
    duration_ranks = duration_ranks - duration_ranks.mean(axis=0)
    duration_norm = np.sqrt((duration_ranks**2).sum(axis=0))

    with np.errstate(invalid="ignore", divide="ignore"):
        correlation = (duration_ranks * finish_ranks[:, None]).sum(axis=0) / (
            duration_norm * finish_norm
        )

    return np.nan_to_num(correlation)
