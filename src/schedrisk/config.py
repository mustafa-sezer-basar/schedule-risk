"""Every number that changes what the reader sees, in one place.

Seeds are fixed. A finding that moves when the seed moves is not a finding,
and keeping the seed in the source is the cheapest way to let anyone check
that claim.

TR:

Okuyucunun gördüğü şeyi değiştiren her sayı, tek bir yerde.

Tohumlar sabit. Tohum değişince kayan bir bulgu, bulgu değildir; tohumu
kaynakta tutmak da bu iddiayı herkesin sınayabilmesinin en ucuz yolu.
"""

from __future__ import annotations

from pathlib import Path

SEED = 20260819
"""The base seed. Studies derive their own from it, never reuse it.

TR: Temel tohum. Çalışmalar kendi tohumlarını bundan türetiyor, bunu yeniden
kullanmıyor.
"""

ITERATIONS = 40_000
"""Simulation runs per scenario.

Chosen from the standard error of a percentile rather than from habit: at this
count the P80 of the case network is stable to well under a tenth of a day
across seeds, which is finer than any estimate feeding it.

TR:

Senaryo başına simülasyon koşusu.

Alışkanlıktan değil, bir yüzdeliğin standart hatasından seçildi: bu sayıda
koşuda örnek ağın P80'i tohumlar arasında bir günün onda birinden çok daha
küçük bir bantta oynuyor; ki bu, onu besleyen hiçbir tahminin
hassasiyetinden ince değil.
"""

SEED_SWEEP = (11, 23, 37, 53, 71)
"""Extra seeds used to show the headline is not one lucky run.

TR: Manşetin tek bir şanslı koşu olmadığını göstermek için ek tohumlar.
"""

CORRELATIONS = (0.0, 0.2, 0.4, 0.6, 0.8)
"""Shared-shock levels swept in the dependence study.

TR: Bağımlılık çalışmasında taranan ortak şok düzeyleri.
"""

PARALLEL_PATHS = (1, 2, 3, 4, 6, 8, 12)
"""Path counts used in the merge-bias demonstration.

TR: Birleşme yanlılığı gösteriminde kullanılan yol sayıları.
"""

INTERVENTION_STRENGTH = 0.20
"""How much a targeted activity improves: twenty percent.

The same figure is used for both intervention types so that the comparison is
between the *targets*, not between the sizes of the two moves.

TR:

Hedeflenen faaliyetin ne kadar iyileştiği: yüzde yirmi.

Aynı oran her iki müdahale tipinde de kullanılıyor ki karşılaştırma iki
hamlenin *büyüklüğü* arasında değil, *hedefleri* arasında olsun.
"""

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
ARTIFACTS = ROOT / "artifacts"
