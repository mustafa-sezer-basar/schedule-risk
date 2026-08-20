"""Turning three-point estimates into sampled durations.

A three-point estimate is not yet a distribution; it is three numbers and an
unstated assumption about what lies between them. The standard PERT reading is
used here: a Beta distribution scaled onto ``[o, p]``, with shape parameters
chosen so that its mean is exactly ``(o + 4m + p) / 6``. That keeps the
simulated activities honest against the deterministic schedule, which uses the
same mean - any difference in the project finish therefore comes from the
shape of the network, not from a quietly different average.

Durations can also be sampled correlated. That option exists because
independence is the assumption most schedule-risk tools make silently, and it
is the assumption most likely to be wrong: the same team, the same
subcontractor and the same optimistic estimator run through many tasks at
once. Section 5 of the findings measures what that assumption is worth.

TR:

Üç noktalı tahminleri örneklenmiş sürelere çevirmek.

Üç noktalı bir tahmin henüz bir dağılım değil; üç sayı ve aralarında ne
olduğuna dair söylenmemiş bir varsayım. Burada standart PERT okuması
kullanılıyor: ``[o, p]`` aralığına ölçeklenmiş bir Beta dağılımı, şekil
parametreleri ortalaması tam olarak ``(o + 4m + p) / 6`` olacak biçimde
seçilmiş. Böylece simüle faaliyetler, aynı ortalamayı kullanan deterministik
takvim karşısında dürüst kalıyor: proje bitişindeki her fark ağın şeklinden
geliyor, sessizce farklılaşmış bir ortalamadan değil.

Süreler ilişkili olarak da örneklenebiliyor. Bu seçenek var çünkü bağımsızlık,
takvim riski araçlarının çoğunun sessizce yaptığı varsayım, ve yanlış olma
ihtimali en yüksek olanı: aynı ekip, aynı taşeron ve aynı iyimser tahminci
birçok görevden birden geçiyor. Bulguların 5. bölümü bu varsayımın kaç gün
ettiğini ölçüyor.
"""

from __future__ import annotations

import numpy as np
from scipy import stats

from .network import Network


def beta_shapes(
    optimistic: np.ndarray, likely: np.ndarray, pessimistic: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The classical PERT shape parameters.

    ``alpha = 1 + 4(m - o)/(p - o)`` and ``beta = 1 + 4(p - m)/(p - o)``. They
    always sum to six, which is why the mean lands on the PERT formula.

    Degenerate activities - those with ``o == p`` - would divide by zero, so
    they are given a symmetric pair and handled separately at sampling time.

    TR:

    Klasik PERT şekil parametreleri.

    ``alpha = 1 + 4(m - o)/(p - o)`` ve ``beta = 1 + 4(p - m)/(p - o)``.
    Toplamları her zaman altı; ortalamanın PERT formülüne oturmasının sebebi
    bu.

    Yozlaşmış faaliyetler; ``o == p`` olanlar; sıfıra bölerdi; onlara
    simetrik bir çift verilip örnekleme sırasında ayrıca ele alınıyor.
    """
    width = pessimistic - optimistic
    safe = np.where(width > 0, width, 1.0)
    alpha = 1 + 4 * (likely - optimistic) / safe
    beta = 1 + 4 * (pessimistic - likely) / safe
    return np.where(width > 0, alpha, 3.0), np.where(width > 0, beta, 3.0)


def sample(
    network: Network, iterations: int, rng: np.random.Generator, correlation: float = 0.0
) -> np.ndarray:
    """A matrix of sampled durations, one row per simulated project.

    Correlation is induced with a Gaussian copula in its equicorrelated form:
    each activity's normal draw is a blend of a private shock and one shock
    shared by the whole run. Blending this way leaves every activity's own
    distribution untouched - the marginals are still exactly the PERT Betas -
    so a correlated run and an independent run differ in their dependence
    structure and in nothing else.

    TR:

    Örneklenmiş süreler matrisi; her simüle proje için bir satır.

    İlişki, Gauss kopulasının eşit-ilişkili biçimiyle veriliyor: her faaliyetin
    normal çekilişi, kendine ait bir şok ile koşunun tamamınca paylaşılan bir
    şokun karışımı. Bu şekilde karıştırmak her faaliyetin kendi dağılımını
    bozmuyor; kenar dağılımlar hâlâ tam olarak PERT Betaları, dolayısıyla
    ilişkili koşu ile bağımsız koşu yalnızca bağımlılık yapılarında ayrışıyor,
    başka hiçbir şeyde değil.
    """
    if not 0.0 <= correlation < 1.0:
        raise ValueError("correlation must be in [0, 1)")

    optimistic = np.array([a.optimistic for a in network.activities])
    likely = np.array([a.likely for a in network.activities])
    pessimistic = np.array([a.pessimistic for a in network.activities])
    alpha, beta = beta_shapes(optimistic, likely, pessimistic)

    private = rng.standard_normal((iterations, len(network)))
    shared = rng.standard_normal((iterations, 1))
    normals = np.sqrt(1 - correlation) * private + np.sqrt(correlation) * shared

    uniforms = stats.norm.cdf(normals)
    unit = stats.beta.ppf(uniforms, alpha, beta)
    durations = optimistic + unit * (pessimistic - optimistic)

    fixed = pessimistic <= optimistic
    if fixed.any():
        durations[:, fixed] = optimistic[fixed]

    return durations
