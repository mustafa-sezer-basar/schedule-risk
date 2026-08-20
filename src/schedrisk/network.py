"""The activity network and the classical critical path calculation.

Everything a Gantt chart does is here, in about a hundred lines: a forward pass
for earliest dates, a backward pass for latest dates, and the difference
between them as float. The activities with no float are the critical path.

The passes are written to take a whole matrix of durations at once - one row
per simulated project - so the deterministic calculation and the twenty
thousand simulated ones run through exactly the same code. That is deliberate:
if the two used different implementations, any difference between them could
be blamed on the implementation instead of on the mathematics.

TR:

Faaliyet ağı ve klasik kritik yol hesabı.

Bir Gantt aracının yaptığı her şey yaklaşık yüz satırda burada: en erken
tarihler için ileri geçiş, en geç tarihler için geri geçiş, ve ikisinin farkı
olarak bolluk. Bolluğu olmayan faaliyetler kritik yolu oluşturuyor.

Geçişler, bir bütün süre matrisini tek seferde alacak şekilde yazıldı, her
simüle edilmiş proje için bir satır. Böylece deterministik hesap ile yirmi bin
simülasyon birebir aynı koddan geçiyor. Bu bilinçli: iki taraf farklı
uygulamalar kullansaydı, aralarındaki her fark matematiğe değil uygulamaya
yıkılabilirdi.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

FLOAT_TOLERANCE = 1e-9
"""Total float below this counts as zero.

Floating point addition down a long path does not return exactly the same
number as the same additions in a different order, so an exact ``== 0`` test
would drop activities that are genuinely critical.

TR:

Bunun altındaki toplam bolluk sıfır sayılıyor.

Uzun bir yol boyunca kayan noktalı toplama, aynı toplamaların farklı sırayla
yapılmış hâliyle birebir aynı sayıyı vermiyor; bu yüzden tam bir ``== 0``
testi gerçekten kritik olan faaliyetleri düşürürdü.
"""


@dataclass(frozen=True)
class Activity:
    """One task, estimated the way project managers actually estimate.

    Three points, not one: the optimistic case, the most likely case and the
    pessimistic case. A single-number estimate is a three-point estimate whose
    spread was thrown away before anyone could look at it, and the spread is
    what this project measures.

    TR:

    Bir görev; proje yöneticilerinin fiilen tahmin ettiği biçimde.

    Tek nokta değil üç nokta: iyimser, en olası ve kötümser durum. Tek sayılık
    bir tahmin, yayılımı kimse bakamadan atılmış bir üç noktalı tahmindir, ve
    bu proje tam olarak o yayılımı ölçüyor.
    """

    key: str
    name: str
    optimistic: float
    likely: float
    pessimistic: float
    predecessors: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not (self.optimistic <= self.likely <= self.pessimistic):
            raise ValueError(f"{self.key}: estimates must satisfy o <= m <= p")
        if self.optimistic < 0:
            raise ValueError(f"{self.key}: a duration cannot be negative")

    @property
    def mean(self) -> float:
        """The PERT expected duration, ``(o + 4m + p) / 6``.

        This is the number a deterministic schedule uses, and the whole
        argument of the project is about what it leaves out.

        TR:

        PERT beklenen süresi, ``(o + 4m + p) / 6``.

        Deterministik bir takvimin kullandığı sayı bu; projenin bütün argümanı
        da bu sayının neyi dışarıda bıraktığıyla ilgili.
        """
        return (self.optimistic + 4 * self.likely + self.pessimistic) / 6

    @property
    def spread(self) -> float:
        """``(p - o) / 6``, the PERT standard deviation approximation.

        TR: ``(p - o) / 6``; PERT standart sapma yaklaşımı.
        """
        return (self.pessimistic - self.optimistic) / 6


@dataclass(frozen=True)
class Pass:
    """The result of running both passes over a matrix of durations.

    TR: Bir süre matrisi üzerinde iki geçişin de koşturulmasının sonucu.
    """

    finish: np.ndarray
    early_start: np.ndarray
    total_float: np.ndarray

    @property
    def critical(self) -> np.ndarray:
        """Boolean matrix: which activities had zero float in which run.

        TR: Mantıksal matris: hangi faaliyet hangi koşuda sıfır bolluktaydı.
        """
        return self.total_float <= FLOAT_TOLERANCE


class Network:
    """A directed acyclic graph of activities, in topological order.

    The order is computed once at construction. Both passes then become plain
    loops over that order, which is what makes them vectorisable: at the moment
    an activity is reached, every predecessor already has a finish date for
    every simulated run.

    TR:

    Faaliyetlerin topolojik sırada tutulduğu yönlü çevrimsiz çizge.

    Sıra kuruluşta bir kez hesaplanıyor. İki geçiş de bu sıra üzerinde düz bir
    döngüye dönüşüyor; vektörleştirilebilir olmalarının sebebi bu: bir
    faaliyete gelindiğinde her öncülünün her simüle koşu için bitiş tarihi
    zaten hazır.
    """

    def __init__(self, activities: list[Activity]) -> None:
        keys = [a.key for a in activities]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate activity key")

        by_key = {a.key: a for a in activities}
        for activity in activities:
            for predecessor in activity.predecessors:
                if predecessor not in by_key:
                    raise ValueError(f"{activity.key}: unknown predecessor {predecessor}")

        self.activities = tuple(_topological(activities, by_key))
        self.keys = tuple(a.key for a in self.activities)
        self.index = {key: i for i, key in enumerate(self.keys)}
        self._preds = tuple(
            np.array([self.index[p] for p in a.predecessors], dtype=int) for a in self.activities
        )
        self._succs = tuple(
            np.array(
                [
                    j
                    for j, other in enumerate(self.activities)
                    if self.keys[i] in other.predecessors
                ],
                dtype=int,
            )
            for i in range(len(self.activities))
        )

    def __len__(self) -> int:
        return len(self.activities)

    @property
    def means(self) -> np.ndarray:
        """PERT expected durations, in network order.

        TR: Ağ sırasında PERT beklenen süreleri.
        """
        return np.array([a.mean for a in self.activities])

    def run(self, durations: np.ndarray) -> Pass:
        """Forward pass, backward pass, float - for every row of ``durations``.

        TR: İleri geçiş, geri geçiş, bolluk; ``durations`` matrisinin her
        satırı için.
        """
        durations = np.atleast_2d(np.asarray(durations, dtype=float))
        if durations.shape[1] != len(self):
            raise ValueError("duration matrix does not match the network")

        runs = durations.shape[0]
        early_start = np.zeros((runs, len(self)))
        early_finish = np.zeros((runs, len(self)))

        for i in range(len(self)):
            preds = self._preds[i]
            if preds.size:
                early_start[:, i] = early_finish[:, preds].max(axis=1)
            early_finish[:, i] = early_start[:, i] + durations[:, i]

        finish = early_finish.max(axis=1)

        late_start = np.zeros((runs, len(self)))
        late_finish = np.empty((runs, len(self)))

        for i in reversed(range(len(self))):
            succs = self._succs[i]
            late_finish[:, i] = late_start[:, succs].min(axis=1) if succs.size else finish
            late_start[:, i] = late_finish[:, i] - durations[:, i]

        return Pass(finish=finish, early_start=early_start, total_float=late_start - early_start)

    def deterministic(self) -> Pass:
        """The single-number schedule: one pass, using the PERT means.

        TR: Tek sayılık takvim: PERT ortalamalarıyla tek bir geçiş.
        """
        return self.run(self.means[None, :])

    def critical_path(self) -> tuple[str, ...]:
        """The keys with zero float under the deterministic durations.

        TR: Deterministik sürelerde sıfır bolluğu olan faaliyetlerin anahtarları.
        """
        critical = self.deterministic().critical[0]
        return tuple(key for key, flag in zip(self.keys, critical, strict=True) if flag)

    def with_replacement(self, key: str, activity: Activity) -> Network:
        """A copy of the network with one activity's estimates replaced.

        Used by the intervention study, where the same network is rebuilt with
        one task shortened or stabilised.

        TR:

        Tek bir faaliyetin tahminleri değiştirilmiş bir ağ kopyası.

        Müdahale çalışmasında kullanılıyor: aynı ağ, tek bir görev kısaltılmış
        ya da istikrarlandırılmış hâlde yeniden kuruluyor.
        """
        replaced = [activity if a.key == key else a for a in self.activities]
        if all(a.key != key for a in self.activities):
            raise ValueError(f"unknown activity {key}")
        return Network(replaced)


def _topological(activities: list[Activity], by_key: dict[str, Activity]) -> list[Activity]:
    """Kahn's algorithm, with a cycle raising rather than looping forever.

    TR: Kahn algoritması; çevrim durumunda sonsuza dek dönmek yerine hata
    fırlatıyor.
    """
    remaining = {a.key: set(a.predecessors) for a in activities}
    ordered: list[Activity] = []

    while remaining:
        ready = sorted(key for key, preds in remaining.items() if not preds)
        if not ready:
            raise ValueError("the activity network contains a cycle")
        for key in ready:
            ordered.append(by_key[key])
            del remaining[key]
        for preds in remaining.values():
            preds.difference_update(ready)

    return ordered
