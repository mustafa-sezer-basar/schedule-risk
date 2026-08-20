"""The experiments, checked for the properties the findings lean on.

A study is only evidence if its controls hold. The interventions must be the
size they claim to be, the stabilising transform must genuinely leave the mean
alone, and the merge-bias networks must genuinely be identical apart from how
many paths they have.

TR:

Deneyler, bulguların dayandığı özelliklere karşı sınanıyor.

Bir çalışma ancak kontrolleri tutuyorsa kanıttır. Müdahaleler iddia ettikleri
büyüklükte olmalı, istikrarlandırma dönüşümü ortalamayı gerçekten yerinde
bırakmalı, ve birleşme yanlılığı ağları yol sayısı dışında gerçekten birebir
aynı olmalı.
"""

from __future__ import annotations

import numpy as np
import pytest

from conftest import ITERATIONS
from schedrisk import case, config, study
from schedrisk.network import Activity, Network
from schedrisk.simulate import run


@pytest.fixture(scope="module")
def merge_rows() -> list[dict]:
    return study.merge_bias(ITERATIONS)


@pytest.fixture(scope="module")
def dependence_rows() -> list[dict]:
    return study.dependence(ITERATIONS)


@pytest.fixture(scope="module")
def intervention_payload() -> dict:
    return study.interventions(ITERATIONS)


def test_the_negative_control_passes() -> None:
    result = study.validation()
    assert result["matches"]
    assert result["simulated_spread"] == pytest.approx(0.0, abs=1e-9)
    assert result["simulated_mean"] == pytest.approx(result["deterministic"])


def test_every_parallel_network_has_the_same_deterministic_finish(
    merge_rows: list[dict],
) -> None:
    """The control that makes the merge-bias figure mean anything.

    TR: Birleşme yanlılığı şeklini anlamlı kılan kontrol.
    """
    dates = {round(row["deterministic"], 6) for row in merge_rows}
    assert len(dates) == 1


def test_the_simulated_finish_grows_with_the_number_of_paths(
    merge_rows: list[dict],
) -> None:
    means = [row["mean"] for row in merge_rows]
    assert means == sorted(means)
    assert means[-1] > means[0] + 5


def test_the_chance_of_the_deterministic_date_collapses_with_paths(
    merge_rows: list[dict],
) -> None:
    probabilities = [row["probability_of_deterministic"] for row in merge_rows]
    assert probabilities == sorted(probabilities, reverse=True)
    assert probabilities[0] > 0.5
    assert probabilities[-1] < 0.05


def test_correlation_shrinks_the_average_overrun(dependence_rows: list[dict]) -> None:
    biases = [row["bias"] for row in dependence_rows]
    assert biases == sorted(biases, reverse=True)
    assert biases[0] > biases[-1]


def test_correlation_widens_the_tail_while_shrinking_the_average(
    dependence_rows: list[dict],
) -> None:
    """The finding that stops "our tasks are correlated" from being reassuring.

    TR: "Bizim görevlerimiz ilişkili" cümlesini rahatlatıcı olmaktan çıkaran
    bulgu.
    """
    assert dependence_rows[-1]["p80"] > dependence_rows[0]["p80"]
    assert dependence_rows[-1]["mean"] < dependence_rows[0]["mean"]


def test_shortening_reduces_the_mean_by_exactly_the_stated_amount() -> None:
    original = Activity("a", "A", 10, 20, 60)
    shortened = study._shorten(original, 0.2)
    assert shortened.mean == pytest.approx(original.mean * 0.8)


def test_shortening_reduces_the_spread_too() -> None:
    original = Activity("a", "A", 10, 20, 60)
    assert study._shorten(original, 0.2).spread == pytest.approx(original.spread * 0.8)


def test_stabilising_leaves_the_mean_exactly_where_it_was() -> None:
    """Not approximately - exactly. The comparison depends on it.

    TR: Yaklaşık değil; tam olarak. Karşılaştırma buna dayanıyor.
    """
    original = Activity("a", "A", 10, 20, 60)
    assert study._stabilise(original, 0.2).mean == pytest.approx(original.mean)


def test_stabilising_reduces_the_spread_by_the_stated_amount() -> None:
    original = Activity("a", "A", 10, 20, 60)
    assert study._stabilise(original, 0.2).spread == pytest.approx(original.spread * 0.8)


@pytest.mark.parametrize("strength", [0.1, 0.2, 0.5, 0.9])
def test_stabilising_keeps_the_estimates_in_order(strength: float) -> None:
    stabilised = study._stabilise(Activity("a", "A", 10, 20, 60), strength)
    assert stabilised.optimistic <= stabilised.likely <= stabilised.pessimistic


def test_a_saturated_criticality_tie_is_broken_by_size() -> None:
    """Several activities are critical in every run; the rule must pick the big one.

    Without the tie-break the rule would return whichever of them the network
    listed first, and would lose the comparison for a reason that has nothing
    to do with the rule itself.

    TR:

    Birden fazla faaliyet her koşuda kritik; kural büyük olanı seçmeli.

    Beraberlik bozulmadan kural, ağın önce listelediğini döndürürdü ve
    karşılaştırmayı kuralın kendisiyle ilgisi olmayan bir sebeple kaybederdi.
    """
    network = Network(
        [
            Activity("tiny", "Tiny", 1, 1, 2),
            Activity("huge", "Huge", 10, 20, 40, ("tiny",)),
        ]
    )
    baseline = run(network, 500, np.random.default_rng(1))
    assert baseline.criticality == pytest.approx(np.ones(2))
    assert study._largest_among_leaders(network, baseline.criticality) == "huge"


def test_every_target_is_a_real_activity(intervention_payload: dict) -> None:
    keys = set(case.network().keys)
    assert set(intervention_payload["targets"].values()) <= keys


def test_the_three_rules_are_all_reported(intervention_payload: dict) -> None:
    rules = {row["rule"] for row in intervention_payload["results"]}
    assert rules == {"critical_path", "criticality", "sensitivity"}


def test_both_intervention_types_are_reported(intervention_payload: dict) -> None:
    kinds = {row["intervention"] for row in intervention_payload["results"]}
    assert kinds == {"shorten", "stabilise"}


def test_shortening_never_loses_to_stabilising_on_the_same_target(
    intervention_payload: dict,
) -> None:
    """Shortening does everything stabilising does, and lowers the mean as well.

    Any result where it lost would mean the two runs were not paired.

    TR:

    Kısaltmak, istikrarlandırmanın yaptığı her şeyi yapıyor ve üstüne
    ortalamayı da düşürüyor.

    Kaybettiği bir sonuç, iki koşunun eşleştirilmemiş olduğu anlamına gelirdi.
    """
    by_target: dict[str, dict[str, float]] = {}
    for row in intervention_payload["results"]:
        by_target.setdefault(row["target"], {})[row["intervention"]] = row["p80_saved"]

    for saved in by_target.values():
        assert saved["shorten"] > saved["stabilise"]


def test_every_intervention_helps_rather_than_hurts(intervention_payload: dict) -> None:
    for row in intervention_payload["results"]:
        assert row["p80_saved"] >= 0


def test_the_prediction_is_recorded_with_the_result(intervention_payload: dict) -> None:
    """The hypothesis travels with the numbers it was made about.

    TR: Hipotez, hakkında kurulduğu sayılarla birlikte taşınıyor.
    """
    assert intervention_payload["prediction"] == study.PREDICTION
    assert "correlation" in study.PREDICTION


def test_the_headline_survives_other_seeds() -> None:
    rows = study.seed_stability(ITERATIONS)
    probabilities = [row["probability_of_deterministic"] for row in rows]
    assert max(probabilities) - min(probabilities) < 0.05
    assert all(p < 0.5 for p in probabilities)


def test_the_seed_sweep_uses_seeds_other_than_the_configured_one() -> None:
    assert config.SEED not in config.SEED_SWEEP
