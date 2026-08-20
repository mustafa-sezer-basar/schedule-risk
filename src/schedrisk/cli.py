"""The command line, so the argument can be watched rather than read about.

``case`` is the one to run first: it prints the deterministic date, then the
probability of meeting it, then the activity that turns out to drive the risk -
which is not on the critical path. That is the whole project in a few seconds.
``study`` is the systematic evidence behind it. ``all`` writes both reports and
the figures.

TR:

Komut satırı; argüman okunmak yerine izlenebilsin diye.

Önce çalıştırılacak olan ``case``: deterministik tarihi, sonra o tarihi tutma
olasılığını, sonra da riski asıl sürükleyen faaliyeti basıyor; ki o faaliyet
kritik yolda değil. Birkaç saniyede projenin tamamı. ``study`` bunun ardındaki
sistematik kanıt. ``all`` iki raporu ve şekilleri yazıyor.
"""

from __future__ import annotations

import argparse
import sys

from . import config, report


def _print_case(iterations: int) -> int:
    payload = report.build_case(iterations)
    finish = payload["finish"]

    print("\n  ACT ONE - the date a Gantt chart prints\n")
    print(f"    deterministic finish        {payload['deterministic_finish']:.1f} days")
    print(f"    critical path               {' > '.join(payload['critical_path'])}")

    print("\n  ACT TWO - the date the project actually finishes\n")
    print(f"    P50                         {finish['p50']:.1f} days")
    print(f"    P80                         {finish['p80']:.1f} days")
    print(f"    P95                         {finish['p95']:.1f} days")
    print(
        f"    chance of meeting the       {payload['probability_of_deterministic'] * 100:.1f}%"
        "\n    deterministic date"
    )

    print("\n  ACT THREE - which activity is actually driving the risk\n")
    disagreement = payload["disagreement"]
    for key, value in payload["top_sensitivity"]:
        print(f"      {key:18} correlation with finish {value:+.3f}")
    print(
        f"\n    most sensitive activity     {disagreement['most_sensitive']}"
        f"\n    on the critical path?       "
        f"{'yes' if disagreement['most_sensitive_on_critical_path'] else 'NO'}"
    )
    print(
        f"    activities ever critical    {disagreement['activities_ever_critical']}"
        f" of {len(payload['activities'])}"
        f"  (the deterministic path names {disagreement['critical_path_length']})"
    )
    print()
    return 0


def _print_study(iterations: int) -> int:
    payload = report.build_study(iterations)

    validation = payload["validation"]
    print("\n  NEGATIVE CONTROL - no uncertainty, so simulation must equal CPM\n")
    print(
        f"    deterministic {validation['deterministic']:.2f}"
        f"    simulated {validation['simulated_mean']:.2f}"
        f"    match: {validation['matches']}"
    )

    print("\n  MERGE BIAS - identical paths added, none of them lengthened\n")
    print("    paths   deterministic   mean    P80     P(meet deterministic)")
    for row in payload["merge_bias"]:
        print(
            f"    {row['paths']:>5}   {row['deterministic']:>13.1f}"
            f"   {row['mean']:>5.1f}  {row['p80']:>5.1f}"
            f"       {row['probability_of_deterministic'] * 100:>5.1f}%"
        )

    print("\n  DEPENDENCE - how much of the bias needs independence to exist\n")
    print("    rho     mean    P80     bias    P(meet deterministic)")
    for row in payload["dependence"]:
        print(
            f"    {row['correlation']:>3.1f}   {row['mean']:>6.1f}  {row['p80']:>6.1f}"
            f"  {row['bias']:>6.1f}      {row['probability_of_deterministic'] * 100:>5.1f}%"
        )

    interventions = payload["interventions"]
    print("\n  INTERVENTIONS - same 20% improvement, three ways of choosing where\n")
    print(f"    targets chosen: {interventions['targets']}")
    print("\n    rule            target         type        P80 saved")
    for row in interventions["results"]:
        print(
            f"    {row['rule']:<14}  {row['target']:<13}  {row['intervention']:<10}"
            f"  {row['p80_saved']:>7.2f} days"
        )

    print("\n  SEED STABILITY - the headline on five other seeds\n")
    print("    seed     P50     P80    P(meet)   most sensitive")
    for row in payload["seed_stability"]:
        print(
            f"    {row['seed']:>4}  {row['p50']:>6.1f}  {row['p80']:>6.1f}"
            f"   {row['probability_of_deterministic'] * 100:>5.1f}%   {row['top_sensitivity']}"
        )
    print()
    return 0


def _write_all(iterations: int) -> int:
    case_path, study_path = report.write(iterations)
    print(f"  wrote {case_path.relative_to(config.ROOT)}")
    print(f"  wrote {study_path.relative_to(config.ROOT)}")

    try:
        from . import plots
    except ImportError:
        print("  matplotlib not installed - figures skipped")
        return 0

    for path in plots.write_all(iterations):
        print(f"  wrote {path.relative_to(config.ROOT)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="schedrisk", description=__doc__)
    parser.add_argument("command", choices=("case", "study", "all"))
    parser.add_argument(
        "--iterations",
        type=int,
        default=config.ITERATIONS,
        help="simulation runs per scenario",
    )
    args = parser.parse_args(argv)

    if args.command == "case":
        return _print_case(args.iterations)
    if args.command == "study":
        return _print_study(args.iterations)
    return _write_all(args.iterations)


if __name__ == "__main__":
    sys.exit(main())
