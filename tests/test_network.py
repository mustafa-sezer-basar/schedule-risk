"""The critical path calculation, checked against dates computed by hand.

These are the tests that matter most. Everything else in the project sits on
top of the two passes, so an error here would not show up as a crash - it
would show up as a plausible wrong answer, which is the failure mode this
whole project is about.

TR:

Kritik yol hesabı, elle hesaplanmış tarihlere karşı sınanıyor.

En çok önem taşıyan testler bunlar. Projedeki her şey iki geçişin üzerinde
duruyor; buradaki bir hata çökme olarak değil, makul görünen yanlış bir cevap
olarak ortaya çıkardı; ki bütün bu projenin konusu tam olarak o hata biçimi.
"""

from __future__ import annotations

import numpy as np
import pytest

from schedrisk.network import FLOAT_TOLERANCE, Activity, Network


def test_a_chain_finishes_at_the_sum_of_its_durations(chain: Network) -> None:
    assert chain.deterministic().finish[0] == pytest.approx(10.0)


def test_every_activity_in_a_chain_is_critical(chain: Network) -> None:
    assert chain.critical_path() == ("a", "b", "c")


def test_the_diamond_finishes_along_its_long_branch(diamond: Network) -> None:
    assert diamond.deterministic().finish[0] == pytest.approx(13.0)


def test_the_short_branch_carries_the_difference_as_float(diamond: Network) -> None:
    total_float = diamond.deterministic().total_float[0]
    assert total_float[diamond.index["short"]] == pytest.approx(6.0)


def test_the_long_branch_has_no_float(diamond: Network) -> None:
    total_float = diamond.deterministic().total_float[0]
    assert total_float[diamond.index["long"]] == pytest.approx(0.0)


def test_the_critical_path_names_only_the_long_branch(diamond: Network) -> None:
    assert diamond.critical_path() == ("start", "long", "end")


def test_float_is_never_negative(diamond: Network) -> None:
    assert (diamond.deterministic().total_float >= -FLOAT_TOLERANCE).all()


def test_early_start_of_a_merge_waits_for_the_slowest_predecessor(diamond: Network) -> None:
    early_start = diamond.deterministic().early_start[0]
    assert early_start[diamond.index["end"]] == pytest.approx(11.0)


def test_many_duration_rows_are_processed_at_once(chain: Network) -> None:
    durations = np.array([[2, 3, 5], [1, 1, 1], [10, 10, 10]], dtype=float)
    assert chain.run(durations).finish == pytest.approx([10.0, 3.0, 30.0])


def test_a_wrong_shaped_duration_matrix_is_rejected(chain: Network) -> None:
    with pytest.raises(ValueError, match="does not match"):
        chain.run(np.zeros((2, 5)))


def test_a_cycle_is_refused_rather_than_looped_over() -> None:
    with pytest.raises(ValueError, match="cycle"):
        Network(
            [
                Activity("a", "A", 1, 1, 1, ("b",)),
                Activity("b", "B", 1, 1, 1, ("a",)),
            ]
        )


def test_an_unknown_predecessor_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown predecessor"):
        Network([Activity("a", "A", 1, 1, 1, ("ghost",))])


def test_a_duplicate_key_is_refused() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        Network([Activity("a", "A", 1, 1, 1), Activity("a", "A again", 1, 1, 1)])


@pytest.mark.parametrize(
    "optimistic,likely,pessimistic",
    [(5, 3, 10), (5, 6, 4), (10, 2, 1)],
)
def test_estimates_out_of_order_are_refused(
    optimistic: float, likely: float, pessimistic: float
) -> None:
    with pytest.raises(ValueError, match="o <= m <= p"):
        Activity("a", "A", optimistic, likely, pessimistic)


def test_a_negative_estimate_is_refused() -> None:
    with pytest.raises(ValueError, match="negative"):
        Activity("a", "A", -1, 0, 1)


@pytest.mark.parametrize(
    "optimistic,likely,pessimistic,expected",
    [(3, 5, 10, 5.5), (10, 20, 60, 25.0), (2, 3, 7, 3.5), (4, 4, 4, 4.0)],
)
def test_the_pert_mean_is_the_textbook_formula(
    optimistic: float, likely: float, pessimistic: float, expected: float
) -> None:
    assert Activity("a", "A", optimistic, likely, pessimistic).mean == pytest.approx(expected)


def test_spread_is_a_sixth_of_the_range() -> None:
    assert Activity("a", "A", 10, 20, 60).spread == pytest.approx(50 / 6)


def test_topological_order_puts_every_predecessor_first(diamond: Network) -> None:
    seen: set[str] = set()
    for activity in diamond.activities:
        assert set(activity.predecessors) <= seen
        seen.add(activity.key)


def test_replacing_an_activity_leaves_the_rest_alone(diamond: Network) -> None:
    shorter = Activity("long", "Long branch", 1, 1, 1, ("start",))
    replaced = diamond.with_replacement("long", shorter)
    assert replaced.deterministic().finish[0] == pytest.approx(7.0)
    assert diamond.deterministic().finish[0] == pytest.approx(13.0)


def test_replacing_an_unknown_activity_is_refused(diamond: Network) -> None:
    with pytest.raises(ValueError, match="unknown activity"):
        diamond.with_replacement("ghost", Activity("ghost", "Ghost", 1, 1, 1))


def test_the_means_vector_follows_network_order(diamond: Network) -> None:
    for key, mean in zip(diamond.keys, diamond.means, strict=True):
        assert mean == pytest.approx(next(a.mean for a in diamond.activities if a.key == key))
