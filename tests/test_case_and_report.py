"""The worked example's shape, and the reports the documents quote from.

TR: İşlenmiş örneğin şekli, ve belgelerin alıntı yaptığı raporlar.
"""

from __future__ import annotations

import json

import pytest

from conftest import ITERATIONS
from schedrisk import case, config, report


@pytest.fixture(scope="module")
def payload() -> dict:
    return report.build_case(ITERATIONS)


def test_the_case_network_builds() -> None:
    assert len(case.network()) == 20


def test_exactly_one_activity_has_no_predecessor() -> None:
    starts = [a.key for a in case.network().activities if not a.predecessors]
    assert starts == ["charter"]


def test_exactly_one_activity_has_no_successor() -> None:
    network = case.network()
    successors = {p for a in network.activities for p in a.predecessors}
    ends = [key for key in network.keys if key not in successors]
    assert ends == ["golive"]


def test_the_network_has_the_merge_points_the_argument_needs() -> None:
    """Three activities wait on more than one predecessor. That is the mechanism.

    TR: Üç faaliyet birden fazla öncülü bekliyor. Mekanizma bu.
    """
    merges = [a.key for a in case.network().activities if len(a.predecessors) > 1]
    assert set(merges) == {"integration", "train_users", "sit", "uat", "cutover_plan"}


def test_every_activity_belongs_to_a_named_stream_or_the_core() -> None:
    for activity in case.network().activities:
        assert case.STREAMS.get(activity.key, "core") in {
            "core",
            "data",
            "build",
            "infra",
            "change",
        }


@pytest.mark.parametrize("count", [1, 2, 5, 9])
def test_parallel_networks_have_one_activity_per_path_plus_the_merge(count: int) -> None:
    assert len(case.parallel_paths(count)) == count + 1


@pytest.mark.parametrize("count", [1, 2, 5, 9])
def test_parallel_networks_all_print_the_same_deterministic_date(count: int) -> None:
    assert case.parallel_paths(count).deterministic().finish[0] == pytest.approx(70 / 3)


def test_the_report_lists_every_activity(payload: dict) -> None:
    assert len(payload["activities"]) == 20


def test_the_reported_percentiles_are_ordered(payload: dict) -> None:
    finish = payload["finish"]
    assert finish["p10"] <= finish["p50"] <= finish["p80"] <= finish["p95"]


def test_the_reported_bias_is_the_difference_it_claims_to_be(payload: dict) -> None:
    expected = payload["finish"]["mean"] - payload["deterministic_finish"]
    assert payload["bias"] == pytest.approx(expected, abs=0.02)


def test_the_deterministic_date_falls_below_the_median(payload: dict) -> None:
    """The headline, asserted rather than merely printed.

    TR: Manşet; sadece basılmakla kalmayıp iddia ediliyor.
    """
    assert payload["deterministic_finish"] < payload["finish"]["p50"]
    assert payload["probability_of_deterministic"] < 0.5


def test_more_activities_are_sometimes_critical_than_the_single_path_names(
    payload: dict,
) -> None:
    disagreement = payload["disagreement"]
    assert disagreement["activities_ever_critical"] > disagreement["critical_path_length"]


def test_activities_on_the_critical_path_are_flagged_consistently(payload: dict) -> None:
    flagged = {a["key"] for a in payload["activities"] if a["on_critical_path"]}
    assert flagged == set(payload["critical_path"])


def test_an_activity_on_the_deterministic_path_is_never_less_than_never_critical(
    payload: dict,
) -> None:
    for activity in payload["activities"]:
        if activity["on_critical_path"]:
            assert activity["criticality"] > 0


def test_the_study_report_carries_all_four_experiments() -> None:
    payload = report.build_study(ITERATIONS)
    assert set(payload) >= {
        "validation",
        "merge_bias",
        "dependence",
        "interventions",
        "seed_stability",
    }


def test_writing_the_reports_produces_readable_json(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(config, "REPORTS", tmp_path)
    monkeypatch.setattr(config, "ITERATIONS", 400)
    case_path, study_path = report.write(400)

    for path in (case_path, study_path):
        assert json.loads(path.read_text(encoding="utf-8"))
