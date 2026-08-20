"""The three measures, and the negative control that has to pass before any of
them mean anything.

TR: Üç ölçüt, ve hiçbirinin anlam taşıyabilmesi için önce geçmesi gereken
negatif kontrol.
"""

from __future__ import annotations

import numpy as np
import pytest

from conftest import ITERATIONS
from schedrisk import case
from schedrisk.network import Activity, Network
from schedrisk.simulate import run


def test_with_no_uncertainty_the_simulation_reproduces_the_critical_path(chain: Network) -> None:
    """The negative control. Nothing else in this file matters if this fails.

    TR: Negatif kontrol. Bu düşerse bu dosyadaki hiçbir şeyin önemi yok.
    """
    simulation = run(chain, 200, np.random.default_rng(1))
    assert simulation.finish == pytest.approx(chain.deterministic().finish[0])


def test_a_certain_project_has_no_spread(chain: Network) -> None:
    simulation = run(chain, 200, np.random.default_rng(2))
    assert simulation.finish.std() == pytest.approx(0.0, abs=1e-12)


def test_a_certain_activity_has_no_sensitivity(chain: Network) -> None:
    simulation = run(chain, 200, np.random.default_rng(3))
    assert simulation.sensitivity == pytest.approx(np.zeros(len(chain)))


def test_an_activity_on_every_path_is_always_critical(diamond: Network) -> None:
    simulation = run(diamond, 500, np.random.default_rng(4))
    assert simulation.criticality[diamond.index["start"]] == pytest.approx(1.0)
    assert simulation.criticality[diamond.index["end"]] == pytest.approx(1.0)


def test_a_branch_with_no_uncertainty_and_large_float_is_never_critical(
    diamond: Network,
) -> None:
    simulation = run(diamond, 500, np.random.default_rng(5))
    assert simulation.criticality[diamond.index["short"]] == pytest.approx(0.0)


def test_two_symmetric_branches_split_the_criticality(uncertain: Network) -> None:
    """Neither branch is "the" critical path; each is critical about half the time.

    A deterministic schedule has to pick one of them and call it critical,
    which is the first place the single-path answer starts to mislead.

    TR:

    İki daldan hiçbiri "asıl" kritik yol değil; her biri zamanın yaklaşık
    yarısında kritik.

    Deterministik bir takvim ikisinden birini seçip kritik ilan etmek zorunda;
    tek yollu cevabın yanıltmaya başladığı ilk yer burası.
    """
    simulation = run(uncertain, ITERATIONS, np.random.default_rng(6))
    left = simulation.criticality[uncertain.index["left"]]
    right = simulation.criticality[uncertain.index["right"]]
    assert left == pytest.approx(0.5, abs=0.05)
    assert right == pytest.approx(0.5, abs=0.05)
    assert left + right == pytest.approx(1.0, abs=0.02)


def test_a_merge_finishes_later_than_either_branch_alone(uncertain: Network) -> None:
    """Merge bias in its smallest form: two paths, no task lengthened.

    TR: Birleşme yanlılığının en küçük hâli: iki yol, hiçbir görev uzatılmadan.
    """
    one = run(case.parallel_paths(1), ITERATIONS, np.random.default_rng(7))
    two = run(case.parallel_paths(2), ITERATIONS, np.random.default_rng(7))

    assert one.deterministic_finish == pytest.approx(two.deterministic_finish)
    assert two.finish.mean() > one.finish.mean() + 1.0


def test_sensitivity_is_positive_for_an_activity_that_can_delay_the_project(
    uncertain: Network,
) -> None:
    simulation = run(uncertain, ITERATIONS, np.random.default_rng(8))
    assert simulation.sensitivity[uncertain.index["left"]] > 0.4


def test_percentiles_are_ordered(uncertain: Network) -> None:
    simulation = run(uncertain, ITERATIONS, np.random.default_rng(9))
    assert simulation.percentile(10) <= simulation.percentile(50) <= simulation.percentile(95)


def test_the_probability_of_the_deterministic_date_is_a_probability(
    uncertain: Network,
) -> None:
    simulation = run(uncertain, ITERATIONS, np.random.default_rng(10))
    assert 0.0 <= simulation.probability_of_deterministic <= 1.0


def test_a_single_path_meets_its_deterministic_date_about_half_the_time() -> None:
    """With one path there is no merge, so the PERT mean is close to the median.

    Close, not equal: the Beta is skewed, so the mean sits a little above the
    median and the deterministic date is met slightly more than half the time.
    Stating the direction is the point - it is the baseline the merged networks
    are compared against.

    TR:

    Tek yol varken birleşme yok; dolayısıyla PERT ortalaması medyana yakın.

    Yakın, eşit değil: Beta çarpık olduğu için ortalama medyanın biraz üstünde
    ve deterministik tarih yarıdan biraz fazla tutuluyor. Asıl mesele yönü
    söylemek; birleşmeli ağların karşılaştırıldığı taban bu.
    """
    simulation = run(case.parallel_paths(1), 40_000, np.random.default_rng(11))
    assert 0.5 < simulation.probability_of_deterministic < 0.62


def test_ranked_returns_the_largest_values_first(uncertain: Network) -> None:
    simulation = run(uncertain, 500, np.random.default_rng(12))
    ranked = simulation.ranked(simulation.criticality, top=3)
    assert [value for _, value in ranked] == sorted((v for _, v in ranked), reverse=True)


def test_the_reported_network_is_the_one_that_was_run(uncertain: Network) -> None:
    simulation = run(uncertain, 100, np.random.default_rng(13))
    assert simulation.network is uncertain


def test_correlated_runs_are_labelled_with_their_correlation(uncertain: Network) -> None:
    simulation = run(uncertain, 100, np.random.default_rng(14), correlation=0.4)
    assert simulation.correlation == 0.4


def test_a_long_tail_activity_outranks_a_tight_one_on_sensitivity() -> None:
    """Two parallel tasks with the same mean but different spreads.

    Only the spread differs, so any difference in how strongly each one
    correlates with the finish date comes from uncertainty alone.

    TR:

    Ortalaması aynı, yayılımı farklı iki paralel görev.

    Yalnızca yayılım farklı; dolayısıyla bitiş tarihiyle ilişki gücündeki her
    fark, tek başına belirsizlikten geliyor.
    """
    network = Network(
        [
            Activity("wide", "Wide", 2, 8, 32, ()),
            Activity("narrow", "Narrow", 10, 11, 12, ()),
            Activity("merge", "Merge", 0, 0, 0, ("wide", "narrow")),
        ]
    )
    simulation = run(network, ITERATIONS, np.random.default_rng(15))
    assert (
        simulation.sensitivity[network.index["wide"]]
        > simulation.sensitivity[network.index["narrow"]]
    )
