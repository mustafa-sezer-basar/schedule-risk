"""The controlled experiments behind the case, and one registered prediction.

The worked example on its own proves nothing: a single network with invented
estimates can be made to say almost anything. Each study here isolates one
mechanism and varies exactly one thing.

TR:

Örneğin arkasındaki kontrollü deneyler ve önceden kaydedilmiş bir tahmin.

İşlenmiş örnek tek başına hiçbir şey kanıtlamıyor: uydurma tahminleri olan tek
bir ağa neredeyse her şey söyletilebilir. Buradaki her çalışma tek bir
mekanizmayı yalıtıyor ve tam olarak tek bir şeyi değiştiriyor.
"""

from __future__ import annotations

import numpy as np

from . import case, config
from .network import Activity, Network
from .simulate import Simulation, run

PREDICTION = (
    "The three targeting rules will disagree about which activity to improve, "
    "and the rule based on duration-finish correlation will save the most P80 "
    "days, because the highest-variance activity sits just off the "
    "deterministic critical path."
)
"""Written before the intervention study was run for the first time.

It is left here whether or not it survived contact with the numbers; a
hypothesis edited afterwards to match the result makes the project look luckier
than it was. Section 6 of the findings reports the verdict.

TR:

Müdahale çalışması ilk kez koşturulmadan önce yazıldı.

Sayılarla karşılaşmaya dayanıp dayanmadığına bakılmaksızın burada bırakılıyor;
sonradan sonuca uyacak şekilde düzenlenen bir hipotez, projeyi olduğundan
şanslı gösterir. Bulguların 6. bölümü hükmü veriyor.
"""


def merge_bias(iterations: int | None = None) -> list[dict]:
    """Add parallel paths without lengthening any of them, and watch the finish move.

    Every path in these networks has the same three-point estimate, so the
    deterministic finish is identical for every path count. Anything the
    simulation reports beyond that number came from the shape of the network
    alone.

    TR:

    Hiçbirini uzatmadan paralel yol ekle ve bitişin kayışını izle.

    Bu ağlardaki her yolun üç noktalı tahmini aynı; dolayısıyla deterministik
    bitiş, yol sayısı ne olursa olsun birebir aynı. Simülasyonun o sayının
    ötesinde bildirdiği her şey yalnızca ağın şeklinden geliyor.
    """
    iterations = iterations or config.ITERATIONS
    rows = []

    for count in config.PARALLEL_PATHS:
        network = case.parallel_paths(count)
        rng = np.random.default_rng(config.SEED)
        simulation = run(network, iterations, rng)
        rows.append(
            {
                "paths": count,
                "deterministic": simulation.deterministic_finish,
                "mean": float(simulation.finish.mean()),
                "p50": simulation.percentile(50),
                "p80": simulation.percentile(80),
                "bias": float(simulation.finish.mean()) - simulation.deterministic_finish,
                "probability_of_deterministic": simulation.probability_of_deterministic,
            }
        )

    return rows


def dependence(iterations: int | None = None) -> list[dict]:
    """Sweep the shared shock and watch the bias shrink.

    Independence is the assumption that makes merge bias as large as it looks.
    If delays share a cause - one team, one supplier, one optimistic estimator -
    the parallel paths stop being independent draws and the merge stops
    punishing the project as hard. This study measures how much of the headline
    is an artefact of that assumption.

    TR:

    Ortak şoku tara ve yanlılığın küçülüşünü izle.

    Birleşme yanlılığını göründüğü kadar büyük yapan varsayım bağımsızlık.
    Gecikmelerin ortak bir sebebi varsa; tek ekip, tek tedarikçi, tek iyimser
    tahminci; paralel yollar bağımsız çekilişler olmaktan çıkıyor ve birleşme
    projeyi o kadar sert cezalandırmıyor. Bu çalışma manşetin ne kadarının o
    varsayımın eseri olduğunu ölçüyor.
    """
    iterations = iterations or config.ITERATIONS
    network = case.network()
    rows = []

    for rho in config.CORRELATIONS:
        rng = np.random.default_rng(config.SEED)
        simulation = run(network, iterations, rng, correlation=rho)
        rows.append(
            {
                "correlation": rho,
                "mean": float(simulation.finish.mean()),
                "p50": simulation.percentile(50),
                "p80": simulation.percentile(80),
                "p95": simulation.percentile(95),
                "bias": float(simulation.finish.mean()) - simulation.deterministic_finish,
                "probability_of_deterministic": simulation.probability_of_deterministic,
            }
        )

    return rows


def _shorten(activity: Activity, strength: float) -> Activity:
    """Scale all three estimates down: the mean and the spread both fall.

    TR: Üç tahmini de aşağı ölçekle: hem ortalama hem yayılım düşüyor.
    """
    factor = 1 - strength
    return Activity(
        activity.key,
        activity.name,
        activity.optimistic * factor,
        activity.likely * factor,
        activity.pessimistic * factor,
        activity.predecessors,
    )


def _stabilise(activity: Activity, strength: float) -> Activity:
    """Shrink all three estimates toward the mean: the spread falls, the mean does not.

    The map is affine and centred on the PERT mean, so the mean is preserved
    exactly rather than approximately. Comparing this against ``_shorten``
    therefore isolates what shortening buys beyond the reduction in spread that
    comes with it.

    TR:

    Üç tahmini de ortalamaya doğru büzüştür: yayılım düşüyor, ortalama düşmüyor.

    Dönüşüm afin ve PERT ortalamasında merkezlenmiş; yani ortalama yaklaşık
    değil tam olarak korunuyor. Bunu ``_shorten`` ile karşılaştırmak,
    kısaltmanın beraberinde getirdiği yayılım düşüşünün ötesinde ne
    kazandırdığını yalıtıyor.
    """
    mean = activity.mean
    keep = 1 - strength
    return Activity(
        activity.key,
        activity.name,
        mean + (activity.optimistic - mean) * keep,
        mean + (activity.likely - mean) * keep,
        mean + (activity.pessimistic - mean) * keep,
        activity.predecessors,
    )


def targets(network: Network, baseline: Simulation) -> dict[str, str]:
    """The activity each of the three rules would tell a manager to attack.

    * ``critical_path`` - the longest task on the deterministic critical path.
      This is what a Gantt chart supports: the path is drawn, the biggest bar
      on it is obvious.
    * ``criticality`` - the task most often on the critical path across runs.
    * ``sensitivity`` - the task whose duration correlates most strongly with
      the project finish.

    TR:

    Üç kuralın her birinin bir yöneticiye saldırmasını söyleyeceği faaliyet.

    * ``critical_path``; deterministik kritik yoldaki en uzun görev. Bir Gantt
      aracının desteklediği şey bu: yol çiziliyor, üzerindeki en büyük çubuk
      göze çarpıyor.
    * ``criticality``; koşular boyunca en sık kritik yolda bulunan görev.
    * ``sensitivity``; süresi proje bitişiyle en güçlü ilişkiyi gösteren görev.
    """
    on_path = network.critical_path()
    by_key = {a.key: a for a in network.activities}
    longest = max(on_path, key=lambda key: by_key[key].mean)

    return {
        "critical_path": longest,
        "criticality": _largest_among_leaders(network, baseline.criticality),
        "sensitivity": network.keys[int(np.argmax(baseline.sensitivity))],
    }


def _largest_among_leaders(network: Network, criticality: np.ndarray) -> str:
    """Break the criticality tie the way a manager would: by size.

    The criticality index saturates. Every activity on a chain with no
    alternative route - the kickoff, the merge points, the go-live - is on the
    critical path in every single run, so a plain ``argmax`` would return
    whichever of them the network happened to list first. That would make the
    rule lose for a reason that has nothing to do with the rule.

    Among the activities tied at the top, the longest one is chosen. This is
    the strongest form of the rule, and it is the form it is tested in.

    TR:

    Kritiklik beraberliğini bir yöneticinin bozacağı gibi boz: büyüklüğe göre.

    Kritiklik endeksi doyuma ulaşıyor. Alternatif rotası olmayan bir zincir
    üzerindeki her faaliyet; başlangıç, birleşme noktaları, devreye alma, her koşuda kritik yolda; dolayısıyla düz bir ``argmax``, ağın hangisini
    önce listelediğine bakarak seçim yapardı. Bu, kuralın kuralla ilgisi
    olmayan bir sebeple kaybetmesi olurdu.

    Tepede berabere kalanlar arasından en uzunu seçiliyor. Kuralın en güçlü
    biçimi bu, ve sınandığı biçim de bu.
    """
    leaders = np.flatnonzero(criticality >= criticality.max() - 1e-12)
    by_key = {a.key: a for a in network.activities}
    return max((network.keys[i] for i in leaders), key=lambda key: by_key[key].mean)


def interventions(iterations: int | None = None) -> dict:
    """Same effort, three targets, two ways of spending it.

    One activity is improved by twenty percent, and the question is only which
    activity. The rules are compared on P80 days saved, because P80 is the
    number a schedule commitment is actually made against - not the mean, and
    certainly not the deterministic date.

    TR:

    Aynı çaba, üç hedef, harcamanın iki yolu.

    Tek bir faaliyet yüzde yirmi iyileştiriliyor; soru sadece hangi faaliyet
    olduğu. Kurallar, kazanılan P80 günü üzerinden karşılaştırılıyor; çünkü bir
    takvim taahhüdü fiilen P80'e karşı veriliyor; ortalamaya değil,
    deterministik tarihe hiç değil.
    """
    iterations = iterations or config.ITERATIONS
    network = case.network()
    rng = np.random.default_rng(config.SEED)
    baseline = run(network, iterations, rng)
    chosen = targets(network, baseline)

    by_key = {a.key: a for a in network.activities}
    rows = []

    for rule, key in chosen.items():
        for label, transform in (("shorten", _shorten), ("stabilise", _stabilise)):
            improved = network.with_replacement(
                key, transform(by_key[key], config.INTERVENTION_STRENGTH)
            )
            # Common random numbers: every run reuses the baseline seed, so the
            # same network has the same underlying draws and only the changed
            # activity's marginal differs. Without this the differences being
            # measured - under a day, some of them - would be buried in the
            # simulation's own noise.
            # TR: Ortak rastgele sayılar: her koşu temel tohumu yeniden
            # kullanıyor; aynı ağ aynı çekilişleri görüyor ve yalnızca
            # değiştirilen faaliyetin kenar dağılımı farklılaşıyor. Bu
            # olmadan ölçülen farklar, bir kısmı bir günün altında -
            # simülasyonun kendi gürültüsünün içinde kaybolurdu.
            result = run(improved, iterations, np.random.default_rng(config.SEED))
            rows.append(
                {
                    "rule": rule,
                    "target": key,
                    "intervention": label,
                    "p80": result.percentile(80),
                    "p80_saved": baseline.percentile(80) - result.percentile(80),
                    "p50_saved": baseline.percentile(50) - result.percentile(50),
                    "mean_saved": float(baseline.finish.mean() - result.finish.mean()),
                }
            )

    return {
        "prediction": PREDICTION,
        "baseline_p80": baseline.percentile(80),
        "baseline_p50": baseline.percentile(50),
        "targets": chosen,
        "distinct_targets": len(set(chosen.values())),
        "results": rows,
    }


def validation(iterations: int = 200) -> dict:
    """The negative control: with no uncertainty, simulation must equal CPM.

    A schedule-risk tool that cannot reproduce the deterministic answer when
    every estimate is a point is not measuring risk, it is measuring its own
    noise. This is cheap to check and it is the first thing that should be
    checked.

    TR:

    Negatif kontrol: belirsizlik yokken simülasyon CPM'e eşit olmak zorunda.

    Her tahmin bir nokta olduğunda deterministik cevabı yeniden üretemeyen bir
    takvim riski aracı, riski değil kendi gürültüsünü ölçüyordur. Bunu kontrol
    etmek ucuz ve kontrol edilecek ilk şey bu.
    """
    collapsed = [
        Activity(a.key, a.name, a.mean, a.mean, a.mean, a.predecessors)
        for a in case.network().activities
    ]
    network = Network(collapsed)
    simulation = run(network, iterations, np.random.default_rng(config.SEED))

    return {
        "deterministic": float(case.network().deterministic().finish[0]),
        "simulated_mean": float(simulation.finish.mean()),
        "simulated_spread": float(simulation.finish.std()),
        "matches": bool(
            np.isclose(simulation.finish, case.network().deterministic().finish[0]).all()
        ),
    }


def seed_stability(iterations: int | None = None) -> list[dict]:
    """The headline, recomputed on five other seeds.

    TR: Manşet, beş ayrı tohumda yeniden hesaplanmış.
    """
    iterations = iterations or config.ITERATIONS
    network = case.network()
    rows = []

    for seed in config.SEED_SWEEP:
        simulation = run(network, iterations, np.random.default_rng(seed))
        rows.append(
            {
                "seed": seed,
                "p50": simulation.percentile(50),
                "p80": simulation.percentile(80),
                "probability_of_deterministic": simulation.probability_of_deterministic,
                "top_sensitivity": simulation.ranked(simulation.sensitivity, 1)[0][0],
            }
        )

    return rows
