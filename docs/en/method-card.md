# 07: Method card

What the method is, what it assumes, and the situations in which its answer
should not be trusted.

## Method

| | |
|---|---|
| Task | Estimate the distribution of a project's finish date, and rank activities by their influence on it |
| Input | Three-point duration estimates and a dependency graph |
| Output | Finish distribution, criticality index per activity, duration–finish rank correlation per activity |
| Technique | Monte Carlo over the critical path method; PERT-Beta marginals; optional Gaussian copula for dependence |
| Iterations | 40,000, fixed seed |

## Assumptions, and what each one costs

| Assumption | If it is wrong |
|---|---|
| The three-point estimates are honest | Everything downstream inherits the error. The model cannot detect a systematically optimistic estimator |
| Duration follows a PERT-Beta on `[o, p]` | Real durations sometimes exceed the pessimistic case. The model cannot produce those at all, so its tail is too short |
| Activities are independent unless a correlation is set | The default overstates merge bias; §5 of [08](simulation-results.md) measures by how much |
| An activity starts when its predecessors finish | No resource contention, no waiting for people. Optimistic in a nameable way ([05](modelling-choices.md), ADR-006) |
| The dependency graph is right | A missing dependency shortens the schedule and creates false parallelism, which inflates merge bias |
| Durations do not depend on the schedule | No crashing, no scope cuts under pressure. Real projects respond to being late |

The last one is the deepest limitation and no Monte Carlo schedule model
escapes it: the model simulates a project that does not react. Real projects
react, usually by quietly reducing scope.

## Why PERT-Beta

Bounded above and below, so the pessimistic estimate means something. Skewable,
so "usually three days, occasionally three weeks" is representable. And with
the classical shape parameters its mean is exactly the PERT mean the
deterministic schedule uses, which is what makes the central comparison fair
rather than rigged.

Alternatives and why not: triangular has the wrong mean for this comparison;
lognormal has no upper bound; uniform throws away the most-likely estimate,
which is the one estimators are best at giving.

## Why rank correlation for sensitivity

The relationship between an activity's duration and the project finish is
monotone but kinked. An activity transmits delay only while it is on the
critical path of that particular run, so its influence switches on partway
through its own range. Pearson correlation would understate exactly the
activities that matter most, the near-critical ones with long tails.

## Reading the two importance measures

| Measure | Says | Blind to |
|---|---|---|
| Criticality index | How often the activity is on the critical path | How much delay it can transmit. Saturates at 1.0 and cannot rank the activities that get there |
| Sensitivity | How strongly its duration moves the finish | Ranks, not days; it does not say how much time an intervention would buy |

Neither is sufficient alone. The criticality index is included here as the
rival hypothesis, and [08](simulation-results.md) §3 measures precisely where it fails:
six activities in the example tie at 1.0 while their sensitivities range from
0.08 to 0.40.

## When not to trust this

- **Chain-shaped networks.** With no merges there is no merge bias, and the
  headline result does not apply. The model is still correct, it just has
  nothing interesting to say.
- **Very few activities.** With three or four tasks the finish distribution is
  dominated by one estimate, and the model mostly restates that estimate.
- **When the estimates came from the deadline.** If durations were reverse-
  engineered from a committed date, the model measures the reverse-engineering.
- **As a forecast of a specific date.** The output is conditional on the
  estimates being right, which is not the same thing as being right.

## What would improve it most

Not a better distribution or more iterations, an estimate archive.

Every assumption above is about the inputs, and only history can test them:
whether pessimistic cases really bound reality, whether particular teams are
systematically optimistic, and whether delays share causes strongly enough to
justify a correlation above zero. A hundred completed activities with estimate
and actual would be worth more than any refinement to the model.

That is the honest state of this project: the mechanism is measured, the
inputs are assumed.
