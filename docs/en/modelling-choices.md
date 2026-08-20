# 05: Decisions

Eight decisions. Each carries the alternative that was rejected and the
condition that would reverse it.

---

## ADR-001: PERT-Beta marginals, mean-matched to the deterministic schedule

**Decision.** Each activity is sampled from a Beta distribution scaled onto
`[o, p]`, with shape parameters chosen so the mean is exactly `(o + 4m + p)/6`;
the same mean the deterministic schedule uses.

**Why.** The comparison is the whole project. If the sampler's average sat
above the deterministic duration, every day of difference could be explained by
that drift rather than by the network. Mean-matching removes the explanation:
whatever the simulation reports beyond 105.2 days came from the merges.

**Rejected: triangular.** Simpler to sample and common in practice, but its
mean is `(o + m + p)/3`, which is not the mean the deterministic schedule uses.
The two would have differed for a reason unrelated to risk.

**Rejected: lognormal.** No natural upper bound. A three-point estimate has a
pessimistic case, and a distribution that ignores it is answering a different
question.

**Reversal.** If an estimate archive showed real durations exceeding the
pessimistic figure often enough to matter, the bounded family would be wrong
and a heavier tail would be needed.

---

## ADR-002: Dependence via a Gaussian copula, not correlated inputs

**Decision.** Correlation is induced by blending a private normal shock with
one shared across the whole run, mapping to uniforms, then inverting each
activity's own Beta.

**Why.** It changes the dependence structure and nothing else. Every activity
keeps exactly the marginal distribution it had, which is asserted at four
correlation levels. Without that property the dependence sweep would confound
"tasks are correlated" with "tasks got longer".

**Rejected: correlating the three-point estimates directly.** Easy, and it
silently moves the means.

**Rejected: a full correlation matrix.** More expressive, and it would need
values nobody has. One equicorrelated parameter is honest about being a
sensitivity knob rather than a measurement.

**Reversal.** If a real programme could say which specific pairs of activities
share a cause, one subcontractor, one scarce specialist, a structured matrix
would be better than a single shared shock.

---

## ADR-003: Common random numbers in the intervention study

**Decision.** The baseline and all six intervention runs use the same seed.

**Why.** The effects being measured are between 0.24 and 3.37 days on a
118-day P80. With independent seeds, the sampling noise in each percentile is
the same order as the smaller effects, and the comparison would be reporting
noise. Sharing the draws makes the runs paired: the only difference between two
runs is the transform applied to one activity.

**Cost.** The estimates share whatever peculiarity that seed has. This is why
the headline is also reported across five other seeds, the pairing improves
the *comparison*, not the generality.

**Reversal.** None foreseen; unpaired comparison of small effects is simply
worse.

---

## ADR-004: The criticality tie is broken by size

**Decision.** When several activities share the top criticality index, the
rival rule picks the longest of them rather than the first in the list.

**Why.** Six activities in the example network have criticality exactly 1.0.
A plain `argmax` would have returned `charter`, a 5.5-day kickoff task, and
the comparison would have been won against a rule crippled by list ordering
rather than by its own logic.

The strongest form of the rival hypothesis is the one worth testing. With the
tie-break the criticality rule picks `uat` and ties with the sensitivity rule,
which is a more interesting and more honest result than an easy win.

**Reversal.** None. Testing against a weakened rival is not evidence.

---

## ADR-005: Interventions are compared on P80, not on the mean

**Decision.** The metric is days saved at the 80th percentile.

**Why.** A schedule commitment is not made against an average. Nobody promises
a date they will miss half the time; they promise one they are reasonably
confident of, and P80 is the conventional stand-in for that confidence.

Choosing the mean would also have favoured a different intervention: reducing
spread barely moves the mean but does move the tail, so a mean-based comparison
would systematically undervalue stabilising work.

**Cost.** A percentile is noisier than a mean, which is what forced ADR-003.

**Reversal.** If an organisation genuinely commits at P50 or P95, the
comparison should be run at that percentile, the code takes it as a parameter.

---

## ADR-006: No resource levelling, no cost dimension

**Decision.** Out of scope, deliberately.

**Why.** Both are real, and both would obscure the finding. Resource contention
introduces a second mechanism that delays projects; cost introduces a second
objective. With three mechanisms in one model, no reader could tell which one
produced the four-day gap.

**Cost.** The model is optimistic in a specific, nameable way: it assumes an
activity starts the moment its predecessors finish. Real projects also wait for
people.

**Reversal.** Once merge bias is understood on its own, adding resource
constraints is the natural next study, and it should be a separate one.

---

## ADR-007: The failed half of the prediction is reported

**Decision.** The hypothesis written before the intervention study was first
run stays in the source verbatim, including the part the numbers contradicted.

**Why.** The prediction had three claims. One held, one held partially, and the
mechanism was wrong: the winning activity is on the deterministic critical
path, not just off it as predicted. Editing the hypothesis afterwards would
have made the project look luckier than it was, and the wrong mechanism turned
out to be more interesting than the right prediction
([08](simulation-results.md) §6).

**Reversal.** None.

---

## ADR-008: No Gantt rendering, no project-file import

**Decision.** No chart of bars, no `.mpp` or XML import, no scheduling UI.

**Why.** Each would make this look like a tool competing with tools that
already exist, and none of them would change a single number. The contribution
is the measurement and the argument, and infrastructure that does not serve
either is cost with no return.

**Cost.** A reader with a real schedule cannot load it without writing twenty
lines of `Activity(...)`. That is a genuine barrier and it is accepted.

**Reversal.** If the findings were to be checked against several real
programmes rather than one constructed example, an importer would become the
cheapest way to do it, and at that point it earns its place.
