"""The sampler, checked against the property that makes the comparison fair.

The deterministic schedule uses the PERT mean. If the sampler's own mean drifted
away from it, every day of difference the project reports could be explained by
that drift instead of by the network. So the first test here is the one that
protects the headline.

TR:

Örnekleyici, karşılaştırmayı adil kılan özelliğe karşı sınanıyor.

Deterministik takvim PERT ortalamasını kullanıyor. Örnekleyicinin kendi
ortalaması ondan kaysaydı, projenin bildirdiği her günlük fark ağ yerine o
kaymayla açıklanabilirdi. Bu yüzden buradaki ilk test, manşeti koruyan test.
"""

from __future__ import annotations

import numpy as np
import pytest

from conftest import ITERATIONS
from schedrisk.durations import beta_shapes, sample
from schedrisk.network import Activity, Network


@pytest.fixture
def spread_network() -> Network:
    return Network(
        [
            Activity("skewed", "Long tail", 10, 20, 60),
            Activity("symmetric", "Symmetric", 5, 10, 15),
            Activity("tight", "Almost certain", 9, 10, 11),
            Activity("fixed", "No uncertainty", 7, 7, 7),
        ]
    )


def test_sampled_means_match_the_pert_means(spread_network: Network) -> None:
    drawn = sample(spread_network, 60_000, np.random.default_rng(1))
    assert drawn.mean(axis=0) == pytest.approx(spread_network.means, abs=0.12)


def test_samples_never_leave_the_three_point_range(spread_network: Network) -> None:
    drawn = sample(spread_network, ITERATIONS, np.random.default_rng(2))
    for i, activity in enumerate(spread_network.activities):
        assert drawn[:, i].min() >= activity.optimistic - 1e-9
        assert drawn[:, i].max() <= activity.pessimistic + 1e-9


def test_an_activity_with_no_range_is_a_constant(spread_network: Network) -> None:
    drawn = sample(spread_network, ITERATIONS, np.random.default_rng(3))
    assert drawn[:, spread_network.index["fixed"]] == pytest.approx(7.0)


def test_a_long_tailed_activity_is_skewed_right(spread_network: Network) -> None:
    drawn = sample(spread_network, 40_000, np.random.default_rng(4))
    column = drawn[:, spread_network.index["skewed"]]
    assert column.mean() > np.median(column)


def test_a_symmetric_estimate_is_not_skewed(spread_network: Network) -> None:
    drawn = sample(spread_network, 40_000, np.random.default_rng(5))
    column = drawn[:, spread_network.index["symmetric"]]
    assert column.mean() == pytest.approx(np.median(column), abs=0.1)


def test_beta_shape_parameters_always_sum_to_six() -> None:
    optimistic = np.array([0.0, 3.0, 10.0, 1.0])
    likely = np.array([1.0, 5.0, 20.0, 1.0])
    pessimistic = np.array([10.0, 10.0, 60.0, 9.0])
    alpha, beta = beta_shapes(optimistic, likely, pessimistic)
    assert alpha + beta == pytest.approx(np.full(4, 6.0))


def test_a_degenerate_range_does_not_divide_by_zero() -> None:
    alpha, beta = beta_shapes(np.array([5.0]), np.array([5.0]), np.array([5.0]))
    assert np.isfinite(alpha).all() and np.isfinite(beta).all()


def test_independent_sampling_leaves_activities_uncorrelated(spread_network: Network) -> None:
    drawn = sample(spread_network, 40_000, np.random.default_rng(6), correlation=0.0)
    observed = _between(spread_network, drawn, "skewed", "symmetric")
    assert abs(observed) < 0.02


def test_a_shared_shock_produces_positive_correlation(spread_network: Network) -> None:
    drawn = sample(spread_network, 40_000, np.random.default_rng(7), correlation=0.6)
    observed = _between(spread_network, drawn, "skewed", "symmetric")
    assert 0.4 < observed < 0.75


@pytest.mark.parametrize("correlation", [0.0, 0.3, 0.6, 0.9])
def test_correlation_does_not_move_the_marginal_means(
    spread_network: Network, correlation: float
) -> None:
    """This is what makes the dependence sweep interpretable.

    If adding correlation also shifted each activity's own average, the change
    in the project finish could not be attributed to dependence.

    TR:

    Bağımlılık taramasını yorumlanabilir kılan şey bu.

    İlişki eklemek her faaliyetin kendi ortalamasını da kaydırsaydı, proje
    bitişindeki değişim bağımlılığa atfedilemezdi.
    """
    drawn = sample(spread_network, 60_000, np.random.default_rng(8), correlation=correlation)
    assert drawn.mean(axis=0) == pytest.approx(spread_network.means, abs=0.25)


@pytest.mark.parametrize("correlation", [-0.1, 1.0, 1.5])
def test_an_impossible_correlation_is_refused(
    spread_network: Network, correlation: float
) -> None:
    with pytest.raises(ValueError, match="correlation"):
        sample(spread_network, 10, np.random.default_rng(9), correlation=correlation)


def test_the_same_seed_reproduces_the_same_matrix(spread_network: Network) -> None:
    first = sample(spread_network, 500, np.random.default_rng(10))
    second = sample(spread_network, 500, np.random.default_rng(10))
    assert (first == second).all()


def _between(network: Network, drawn: np.ndarray, first: str, second: str) -> float:
    """Correlation between two named activities' sampled durations.

    Named rather than positional: the network stores activities in topological
    order, so a column index is not the order they were written in.

    TR:

    Adı verilen iki faaliyetin örneklenmiş süreleri arasındaki ilişki.

    Konumla değil adla: ağ, faaliyetleri topolojik sırada tutuyor; yani bir
    sütun indisi, yazıldıkları sıra değil.
    """
    left = drawn[:, network.index[first]]
    right = drawn[:, network.index[second]]
    return float(np.corrcoef(left, right)[0, 1])
