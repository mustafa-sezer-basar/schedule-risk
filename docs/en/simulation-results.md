# 08: Findings

Every number here comes from `reports/case.json` or `reports/study.json`,
written by `schedrisk all`. 40,000 iterations, seed 20260819.

---

## 1. The deterministic date is met 34% of the time

| | days |
|---|---|
| Deterministic (CPM) | 105.2 |
| Simulated mean | 109.6 |
| P50 | 109.2 |
| P80 | 117.8 |
| P95 | 126.3 |

**Probability of finishing on or before the deterministic date: 34.0%.**

Nothing was made pessimistic to produce this. Each activity is sampled from a
distribution whose mean is exactly the duration the deterministic schedule
used. The 4.4-day gap is a property of the network, not of the estimates.

The practical reading: a critical-path date is not a middle estimate. It is
roughly what happens if every parallel stream lands on its average at the same
time, which is an unlikely event and gets less likely as streams are added.

![Finish distribution](../../artifacts/finish-distribution.png)

---

## 2. Adding parallel work makes the project later without lengthening any task

The cleanest experiment in the project. Networks of `k` identical, independent
tasks merging at a single milestone. Every task has the same three-point
estimate `(10, 20, 50)`, so the deterministic finish is 23.3 days for every
value of `k`.

| Parallel paths | Deterministic | Simulated mean | P80 | P(meet deterministic) |
|---|---|---|---|---|
| 1 | 23.3 | 23.4 | 29.7 | 53.8% |
| 2 | 23.3 | 27.4 | 33.2 | 29.0% |
| 3 | 23.3 | 29.6 | 34.9 | 15.7% |
| 4 | 23.3 | 31.1 | 36.0 | 8.5% |
| 6 | 23.3 | 33.0 | 37.4 | 2.5% |
| 8 | 23.3 | 34.3 | 38.4 | 0.7% |
| 12 | 23.3 | 35.9 | 39.6 | 0.07% |

Twelve parallel paths finish **12.6 days later** than one, with the same
deterministic date and no task lengthened.

The mechanism is `E[max(A,B)] > max(E[A],E[B])`. A merge waits for the slowest
of several draws; the deterministic schedule takes each path's average and
picks the longest of the averages. Those are different quantities and the gap
grows with the number of paths.

This inverts a common instinct. Parallelising work shortens the deterministic
schedule and simultaneously reduces the chance of meeting it, the plan looks
better and the outcome gets worse.

![Merge bias](../../artifacts/merge-bias.png)

---

## 3. The criticality index cannot rank the activities that matter most

Six of twenty activities have a criticality index of exactly **1.0**; they are
on the critical path in all 40,000 runs. The index says they are equally
critical. Their sensitivities:

| Activity | Criticality | Sensitivity |
|---|---|---|
| uat | 1.00 | 0.395 |
| sit | 1.00 | 0.279 |
| cutover_plan | 1.00 | 0.189 |
| charter | 1.00 | 0.134 |
| team | 1.00 | 0.132 |
| golive | 1.00 | 0.085 |

A **4.6-fold** difference in influence, invisible to the measure that calls
them identical. The index saturates, and everything interesting happens above
the ceiling.

The converse also holds:

| Activity | Criticality | Sensitivity | On the deterministic path |
|---|---|---|---|
| data_clean | 0.37 | 0.350 | **no** |
| cutover_plan | 1.00 | 0.189 | yes |

`data_clean` is on the critical path in barely more than a third of runs and
still moves the finish date nearly twice as much as an activity that is on it
every time. Frequency is not influence.

![Criticality against sensitivity](../../artifacts/criticality-vs-sensitivity.png)

---

## 4. The single critical path names nine activities; fourteen are sometimes critical

The deterministic critical path has 9 activities. Across the simulation, **14 of
20** are critical in at least one run.

Five activities that the Gantt chart labels as having float turn out to control
the finish date in some scenarios, the whole data-migration stream among them,
at a criticality index of 0.37.

The managerial consequence is concrete: float is not permission to ignore. An
activity with 3 days of deterministic float and a 50-day range is not safe, it
is merely not currently critical.

---

## 5. Correlation shrinks the average overrun and widens the tail

The most counterintuitive result here, and it cuts against the reassurance that
"our tasks all move together anyway".

| Correlation | Mean | P50 | P80 | P95 | Bias | P(meet deterministic) |
|---|---|---|---|---|---|---|
| 0.0 | 109.6 | 109.2 | 117.8 | 126.3 | +4.4 | 34.0% |
| 0.2 | 108.9 | 108.3 | 121.8 | 135.0 | +3.8 | 41.8% |
| 0.4 | 108.2 | 107.2 | 124.6 | 141.6 | +3.1 | 46.1% |
| 0.6 | 107.4 | 105.9 | 126.8 | 147.1 | +2.3 | 48.8% |
| 0.8 | 106.5 | 104.2 | 128.4 | 151.5 | +1.3 | 51.3% |

As correlation rises the average overrun falls from 4.4 days to 1.3, and the
probability of meeting the deterministic date rises from 34% to 51%. So far
this sounds like good news.

**P95 rises from 126 days to 152.** The tail gets 25 days worse.

Both moves come from the same cause. Independent paths average out at merges,
which is what creates merge bias; correlated paths do not average out, so the
bias shrinks, but nothing else averages out either, so the whole project moves
together and the bad case gets much worse.

Two consequences:

- The 34% headline is the *optimistic* reading. It assumes independence, which
  is the assumption that maximises merge bias but minimises tail risk.
- "Our delays share a common cause" is not comforting. It improves the median
  and damages the commitment.

![Dependence](../../artifacts/dependence.png)

---

## 6. The registered prediction: one claim held, the mechanism was wrong

Written in `study.py` before the intervention study was first run, and left
there unedited:

> The three targeting rules will disagree about which activity to improve, and
> the rule based on duration-finish correlation will save the most P80 days,
> because the highest-variance activity sits just off the deterministic
> critical path.

Three claims. The result:

| Claim | Verdict |
|---|---|
| The three rules will disagree | **Partly.** Two of three chose the same activity; there were two distinct targets, not three |
| The correlation rule saves the most P80 days | **Held**, but tied with the criticality rule, which picked the same activity |
| Because the high-variance activity sits just off the critical path | **Wrong.** The winner, `uat`, is on the deterministic critical path |

The wrong mechanism is the interesting part. The activity that sits just off the
path; `data_clean`, criticality 0.37; ranks third on sensitivity, not first.
What wins is not being *near* the path but being *unavoidable*: `uat` is on
every path in every run, so its duration converts one-for-one into finish date.
`custom_dev` is longer and on the deterministic path, but only critical 51% of
the time, because its branch has to win a race against configuration and the
data stream.

The prediction reasoned about variance. The mechanism turned out to be
inescapability.

---

## 7. Where to shorten is not where to stabilise

Same 20% improvement, applied to one activity. All seven runs share a seed, so
the differences are paired ([05](modelling-choices.md), ADR-003). Baseline P80 =
117.81 days.

| Rule | Target | Intervention | P80 saved | P50 saved |
|---|---|---|---|---|
| criticality / sensitivity | uat | shorten | **3.37** | 3.15 |
| critical path | custom_dev | shorten | 2.86 | 2.43 |
| critical path | custom_dev | stabilise | 0.70 | 0.30 |
| criticality / sensitivity | uat | stabilise | 0.24 | 0.02 |

Two readings.

**Targeting.** The simulation-based rules beat the Gantt-based rule by 0.51
days; about 18% more benefit for the same effort. Real, paired, and modest.
The honest summary is that the deterministic critical path picks a defensible
target, just not the best one.

**The two interventions rank targets in opposite orders.** Shortening pays most
on `uat`; stabilising pays most on `custom_dev`; three times as much as
stabilising `uat`. Reducing the spread of an unavoidable activity only narrows
the distribution around it. Reducing the spread of a *competing* activity
changes how often its branch wins the merge race, which is worth more.

**And stabilising is weak overall.** The best stabilising intervention saves
0.70 days against 3.37 for shortening. On this network the common advice to
"reduce variability" is worth about a fifth of just making the work shorter.

---

## 8. The negative control passes exactly

With every three-point estimate collapsed to its mean, the simulation returns
105.16666666666669 days against the deterministic 105.16666666666666, a
difference in the fourteenth decimal place, and a standard deviation of
2.8e-14 across runs.

This is the least interesting result and the one that licenses the other seven.
A model that cannot reproduce the textbook answer when there is nothing to
simulate is measuring its own noise.

---

## Stability

The headline on five seeds other than the one used throughout:

| Seed | P50 | P80 | P(meet deterministic) | Most sensitive |
|---|---|---|---|---|
| 11 | 109.15 | 117.67 | 34.2% | uat |
| 23 | 109.10 | 117.64 | 34.3% | uat |
| 37 | 109.09 | 117.52 | 34.4% | uat |
| 53 | 109.12 | 117.70 | 34.5% | uat |
| 71 | 109.13 | 117.76 | 34.2% | uat |

Spread of 0.3 percentage points on the headline and 0.24 days on P80. The
ranking of the most influential activity is unchanged across all five.

## What none of this shows

The example network is constructed. Its estimates are invented, and a network
with different parallel structure would produce different magnitudes.

What is not specific to the example is the mechanism. Finding 2 is measured on
label-free networks whose only property is how many identical paths merge, and
merge bias appears there with nothing else present to explain it. The
magnitudes belong to this example; the direction does not.
