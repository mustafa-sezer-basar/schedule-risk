# The simulation engine: network, durations and operations

## 01: Overview

### The problem

Every project schedule is presented as a date. Behind that date is a critical
path: the longest chain of dependent tasks, computed from one duration estimate
per task. The chain is drawn, the date is printed, and the date becomes a
commitment.

The estimates it was built from were never single numbers. Anyone who has been
asked how long a task will take answers with a range, and the range is thrown
away; averaged into a point; before the schedule is drawn. What this project
measures is what gets thrown away with it.

### Scope

One question, answered three ways on the same twenty-activity network:

1. **When does the project finish?** A deterministic schedule says one date.
   Simulation says a distribution. The interesting part is where the
   deterministic date lands on that distribution.
2. **Which activities are critical?** A deterministic schedule names one path.
   Simulation gives every activity a frequency.
3. **Which activities actually move the finish date?** A deterministic
   schedule cannot ask this at all.

The three answers do not agree, and every finding in this project is a
disagreement between them.

### What is not in scope

| Not here | Why |
|---|---|
| Resource levelling | A different problem: this project assumes work starts when its predecessors finish |
| Cost and earned value | Schedule only. Cost risk needs a cost model, and mixing the two hides which one is driving the answer |
| Gantt rendering, MS Project import | Would make the project look like a tool. It is a measurement ([05](modelling-choices.md), ADR-008) |
| Calibrating estimates against history | Requires a real estimate archive. Everything here takes the three-point estimates as given |

The last row is the honest limit of the whole exercise: this measures what
follows from the estimates, not whether the estimates are any good.

### Acceptance criteria

The project is only worth reading if all of these hold, and each is asserted by
a test rather than claimed in prose:

| Criterion | Where it is checked |
|---|---|
| With zero uncertainty, the simulation reproduces the critical path calculation exactly | `test_the_negative_control_passes` |
| Sampled activity durations have the PERT mean the deterministic schedule uses | `test_sampled_means_match_the_pert_means` |
| Adding correlation does not shift any activity's own average | `test_correlation_does_not_move_the_marginal_means` |
| The parallel-path networks differ only in how many paths they have | `test_every_parallel_network_has_the_same_deterministic_finish` |
| The stabilising intervention leaves the mean exactly where it was | `test_stabilising_leaves_the_mean_exactly_where_it_was` |
| The headline does not depend on one seed | `test_the_headline_survives_other_seeds` |

The first one matters most. A schedule-risk tool that cannot return the textbook
answer when every estimate is certain is measuring its own noise.

### The headline

The example project's deterministic finish is **105.2 days**. Simulated 40,000
times from the same estimates, it finishes:

| | days |
|---|---|
| Deterministic (CPM) | 105.2 |
| P50 | 109.2 |
| P80 | 117.8 |
| P95 | 126.3 |

**The deterministic date is met in 34% of runs.** Nothing was made pessimistic
to produce this: the simulation uses exactly the mean the deterministic
schedule uses, activity by activity. The four-day gap comes from the shape of
the network, not from the estimates.

All findings, with the numbers behind them: [08; Findings](simulation-results.md).

### Reading order

| | |
|---|---|
| [02; Architecture](simulation-engine.md) | The two passes, the sampler, the three measures |
| [03; Data and schemas](simulation-engine.md) | The estimate contract and the report format |
| [04; Security and compliance](simulation-engine.md) | What data a real deployment would touch |
| [05; Decisions](modelling-choices.md) | Eight decisions, each with the condition that would reverse it |
| [06; Operations and scaling](simulation-engine.md) | Measured runtime, and where it stops scaling |
| [07; Method card](method-card.md) | What the method assumes, and when not to trust it |
| [08; Findings](simulation-results.md) | Eight findings, including the prediction that failed |

## 02: Architecture

Six modules, no framework, no persistence layer. The whole program is a
function from three-point estimates to three measures.

### Components

| Module | Responsibility |
|---|---|
| `network.py` | The activity graph, the forward and backward passes, float |
| `durations.py` | Three-point estimates to sampled durations, optionally correlated |
| `simulate.py` | Runs the network many times; computes the three measures |
| `case.py` | The twenty-activity example and the label-free parallel networks |
| `study.py` | The four controlled experiments and the registered prediction |
| `report.py`, `plots.py`, `cli.py` | Output. No calculation lives here |

### Data flow

```
three-point estimates
        |
        v
  Gaussian copula  ---(correlation)
        |
        v
  PERT-Beta inverse CDF
        |
        v
  duration matrix  (runs x activities)
        |
        v
  forward pass -> earliest dates -> project finish
  backward pass -> latest dates -> total float
        |
        +--> finish distribution
        +--> criticality index   (share of runs with zero float)
        +--> sensitivity         (rank correlation of duration with finish)
```

### One code path for both answers

The deterministic schedule and the 40,000 simulated ones go through the same
two passes. `Network.run` takes a matrix of durations; the deterministic case
is a matrix with one row, holding the PERT means.

This is not a convenience. If the two used separate implementations, any
difference between them could be blamed on the implementation. Sharing the code
means every day of difference has to come from the durations, and the negative
control proves it: collapse every estimate to a point and the simulation
returns the deterministic answer to fourteen decimal places.

### The two passes

**Forward.** In topological order, an activity starts when its last predecessor
finishes:

```
early_start[i]  = max(early_finish[predecessors])
early_finish[i] = early_start[i] + duration[i]
project_finish  = max(early_finish)
```

**Backward.** In reverse topological order, an activity must finish before its
earliest successor has to start:

```
late_finish[i] = min(late_start[successors])   # or project_finish if none
late_start[i]  = late_finish[i] - duration[i]
total_float[i] = late_start[i] - early_start[i]
```

Zero float means critical. Because floating-point addition down a long path
does not reproduce the same sum as the same additions in a different order, the
test is against a tolerance rather than exact equality.

Both loops are over activities, not over runs: at each step the whole column of
40,000 values is updated at once. That is why the runtime is dominated by
sampling rather than by the graph traversal ([06](simulation-engine.md)).

### Why the merge is the whole story

The forward pass contains one `max`, and that `max` is the mechanism behind
every finding here.

`E[max(A, B)] > max(E[A], E[B])` whenever A and B can vary. A deterministic
schedule computes the right-hand side: it takes each path's average and picks
the longest. The project experiences the left-hand side: it waits for whichever
path is actually slowest **this time**, and the slowest of several draws is
above the average of any one of them.

So the deterministic date is not the middle of anything. It is roughly the date
you would hit if every parallel stream came in at its average simultaneously,
which is an event with a low probability that falls as streams are added.

### The three measures

| Measure | Definition | What it answers |
|---|---|---|
| Finish distribution | 40,000 values of `project_finish` | When will it be done, with what confidence |
| Criticality index | Share of runs in which total float is zero | How often is this activity on the path |
| Sensitivity | Spearman correlation of an activity's duration with the project finish | If this activity slips, does the project |

Rank correlation rather than linear: the relationship is monotone but kinked.
An activity only transmits delay while it is on the critical path of that
particular run, so its influence switches on partway up its own range.

The criticality index is included as the rival hypothesis, not as a supporting
measure; [08](simulation-results.md) §3 is about where it fails.

### What the architecture deliberately lacks

| Absent | Reason |
|---|---|
| A database | The output is two JSON files and four figures. Anything more would be storage for its own sake |
| A scheduling DSL or file format | Fifteen lines of `Activity(...)` are more readable than a parser and its error messages |
| Parallelism | 40,000 runs of a 20-activity network take about ten seconds. Adding processes would add failure modes and save nothing |
| Configurable distributions | One distribution family, argued for in [07](method-card.md). A menu of them would invite tuning until the answer looks right |

The last one is a scope decision with teeth: being able to change the
distribution until the finding appears would make the finding worthless.

## 03: Data and schemas

There is no input file and no database. The data is the activity list in
`case.py` and the two reports the program writes. This document is the contract
for both.

### The activity

```python
Activity(
    key="data_clean",            # unique, stable, used in reports and figures
    name="Data cleansing",       # human label
    optimistic=10,               # o
    likely=20,                   # m
    pessimistic=60,              # p
    predecessors=("data_map",),  # keys, must already exist
)
```

Validated at construction, not at use:

| Rule | Rejected with |
|---|---|
| `o <= m <= p` | `estimates must satisfy o <= m <= p` |
| `o >= 0` | `a duration cannot be negative` |
| Every predecessor key exists | `unknown predecessor <key>` |
| No duplicate keys | `duplicate activity key` |
| The graph is acyclic | `the activity network contains a cycle` |

Rejecting at construction matters because the alternative is a cycle detected
as a hang, or an unknown predecessor silently treated as no predecessor, which
would shorten the schedule and look like good news.

### Derived quantities

| Quantity | Formula |
|---|---|
| PERT mean | `(o + 4m + p) / 6` |
| PERT spread | `(p - o) / 6` |
| Beta shape α | `1 + 4(m - o)/(p - o)` |
| Beta shape β | `1 + 4(p - m)/(p - o)` |

α and β always sum to six, which is exactly why the sampled mean lands on the
PERT mean. Where `o == p` the shapes are undefined; those activities are held
constant instead, which is the correct reading of an estimate with no range.

### The example network

Twenty activities, four parallel streams, five activities with more than one
predecessor:

| Stream | Activities |
|---|---|
| core | charter, team |
| data | data_audit, data_map, data_clean, data_load |
| build | process_design, config, custom_dev, integration |
| infra | infra_spec, infra_build, security_review |
| change | training_plan, materials, train_users |
| convergence | sit, uat, cutover_plan, golive |

The merge points; `integration`, `train_users`, `sit`, `uat`, `cutover_plan`;
are the structure the findings depend on. A test asserts the set, so removing a
dependency to simplify the example would fail loudly rather than quietly
weakening the argument.

### `reports/case.json`

```jsonc
{
  "iterations": 40000,
  "seed": 20260819,
  "activities": [
    {
      "key": "data_clean",
      "name": "Data cleansing",
      "stream": "data",
      "optimistic": 10, "likely": 20, "pessimistic": 60,
      "mean": 25.0, "spread": 8.333,
      "on_critical_path": false,   // under the deterministic durations
      "criticality": 0.3679,       // share of runs with zero float
      "sensitivity": 0.3503        // rank correlation with project finish
    }
  ],
  "critical_path": ["charter", "team", "..."],
  "deterministic_finish": 105.17,
  "finish": { "mean": 109.58, "sd": 9.76,
              "p10": 97.26, "p50": 109.17, "p80": 117.81, "p95": 126.31 },
  "probability_of_deterministic": 0.3399,
  "bias": 4.42,
  "top_criticality": [["charter", 1.0], ["team", 1.0]],
  "top_sensitivity": [["uat", 0.3951], ["custom_dev", 0.3837]],
  "disagreement": {
    "most_sensitive": "uat",
    "most_sensitive_on_critical_path": true,
    "most_critical": "charter",
    "critical_path_length": 9,
    "activities_ever_critical": 14,
    "criticality_saturated": 6      // activities tied at exactly 1.0
  }
}
```

`bias` is `finish.mean - deterministic_finish`, and a test asserts that it
really is that difference rather than a separately computed number that might
drift.

### `reports/study.json`

Five keys, one per experiment:

| Key | Shape | Varies |
|---|---|---|
| `validation` | object | Nothing, the negative control |
| `merge_bias` | row per path count | Number of identical parallel paths |
| `dependence` | row per correlation | Shared shock, 0 to 0.8 |
| `interventions` | targets, baseline, six result rows | Which activity is improved, and how |
| `seed_stability` | row per seed | The seed only |

Every row carries both the deterministic figure and the simulated ones, so no
reader has to trust a difference that was computed elsewhere.

### Determinism

Fixed seed, `numpy.random.default_rng`. The same command produces byte-identical
reports on the same NumPy version. The intervention study goes further and
reuses one seed across the baseline and all six variants, so the differences
between them are paired rather than each carrying its own sampling noise
([05](modelling-choices.md), ADR-003).

### Bilingual source

Within any comment or docstring, everything before the `TR:` marker is English
and everything from the marker on is Turkish. `tools/localize.py` splits a file
into one language; the test suite asserts that both halves of every file still
parse and still describe the identical program.

## 04: Security and compliance

### What this program touches

Nothing. No network access, no file reads, no credentials, no personal data.
The only inputs are twenty hard-coded activities; the only outputs are two JSON
files and four PNGs written under the project directory.

That makes this the shortest security document in the portfolio, and writing it
anyway is deliberate: the reason there is nothing to protect is a design
outcome, not luck.

### What a real deployment would touch

The moment this runs on a real programme, the input stops being harmless.

| Data | Sensitivity |
|---|---|
| Activity list and dependencies | Reveals delivery approach and internal structure |
| Three-point estimates | Commercially sensitive: the pessimistic figure is what a bidder does not want a client to see |
| Named owners per activity | Personal data under KVKK/GDPR once a person is identified |
| The finish distribution itself | The most sensitive output. "We have a 34% chance of hitting the date we committed to" is a contractual liability if it leaks |

The last row is the one that actually matters and is easy to miss: the output
of an honest risk analysis is more sensitive than its input.

Consequences for a real deployment:

- **Do not publish P-values outside the team that owns them.** An internal P80
  and a contractual date are different objects; conflating them in a shared
  report turns analysis into evidence against the organisation.
- **Owner names are pseudonymisable.** The calculation never needs a person, it
  needs a role. Personal data does not have to enter the model at all.
- **Estimate archives are the asset.** A history of estimate-versus-actual is
  more valuable and more sensitive than any single schedule, because it
  calibrates every future one.

### Threat model of the calculation itself

Not attackers; this is a local program. The threats are ways of getting a
confidently wrong answer.

| Threat | Effect | Control | Residual risk |
|---|---|---|---|
| Sampler mean drifts from the PERT mean | The reported bias is the sampler's, not the network's | Mean asserted against the analytic value | Tolerance is 0.12 days at 60,000 draws |
| Simulation disagrees with CPM at zero variance | Everything downstream is noise | Negative control test, exact match | None: the assertion is exact |
| Correlation shifts the marginals | The dependence sweep becomes uninterpretable | Copula construction; marginals asserted at four correlation levels | Tolerance 0.25 days |
| Unpaired comparison in the intervention study | Effects under a day drown in sampling noise | Common random numbers across all seven runs | Effects are paired, but still specific to this network |
| Findings ride on one lucky seed | The headline is an artefact | Five-seed sweep reported alongside | Spread of 0.3 percentage points, reported |
| A cycle or dangling dependency in the network | Hang, or a silently shortened schedule | Rejected at construction | None for this failure mode |

### Licence

MIT. The activity estimates are invented; there is no third-party data, no
scraped source, and no client material in this repository.

### Why the compliance angle is worth a page at all

A schedule-risk model produces a number that can embarrass its owner. The
technically correct behaviour; publish the distribution, name the probability
- is the behaviour most likely to get the tool switched off.

That is a governance problem, not a modelling one, and it belongs in the
document because it determines whether the model survives contact with an
organisation. The design implication is small and specific: the tool reports
probabilities, and the decision about who sees which probability is left
explicitly to the owner rather than being buried in a default.

## 06: Operations and scaling

Measured on the machine this was developed on: Intel Core (13th gen mobile),
Python 3.14, NumPy 2.5, SciPy 1.18. Single process, no parallelism.

### Runtime, measured

Twenty-activity network, timings in seconds:

| Iterations | Sampling | Both passes | Full run incl. measures |
|---|---|---|---|
| 1,000 | 0.02 | <0.01 |; |
| 10,000 | 0.21 | 0.01 |; |
| 40,000 | 0.83 | 0.02 | 2.66 |
| 160,000 | 7.83 | 0.34 |; |

Two things worth noticing.

**The graph traversal is not the cost.** Both passes over 40,000 runs take
0.02 seconds; under one percent of the total. The intuition that a critical
path calculation is the expensive part is wrong here; it is forty lines of
vectorised arithmetic over columns.

**The cost is the inverse Beta CDF.** Sampling is forty times the cost of the
passes. The rest of the full run; about 1.8 seconds; is the rank correlation,
which ranks 40,000 values per activity.

At 160,000 iterations sampling grows faster than linearly. The matrices are
past comfortable cache size at that point; this is a memory effect, not an
algorithmic one.

### The whole pipeline

`schedrisk all` regenerates both reports and all four figures: **72 seconds.**
That covers the case run plus nineteen more simulations across the four
studies.

Seventy-two seconds is a deliberate choice, not a limit. It is short enough
that every number in `docs/` can be regenerated before a commit, which is what
makes the rule "no figure is typed by hand" enforceable rather than aspirational.

### Scaling with the network

20,000 iterations, chain networks of increasing length:

| Activities | Time |
|---|---|
| 20 | 1.4 s |
| 100 | 7.1 s |
| 400 | 29.2 s |

Roughly linear, as expected: both passes are one loop over activities, and
sampling is one Beta inversion per activity per run.

A four-hundred-activity programme schedule at 40,000 iterations would be about
a minute. That is comfortably inside the range where a person waits for an
answer, so no optimisation is justified.

### How many iterations are enough

40,000, chosen from the stability of the number being reported rather than by
habit. Across five independent seeds:

| | spread across seeds |
|---|---|
| P50 | 109.09 – 109.15 days |
| P80 | 117.52 – 117.76 days |
| Probability of the deterministic date | 34.2% – 34.5% |

A quarter of a day of variation in P80 is finer than any estimate feeding the
model. Adding iterations would buy precision the inputs cannot support.

The rule generalises: iteration count should be set by the precision of the
statistic being reported, and reported alongside it. A P95 or a P99 needs more
runs than a P50 for the same stability, because fewer samples land in the tail.

### Failure modes in operation

| Symptom | Cause | Where it surfaces |
|---|---|---|
| Program hangs at construction | Cyclic dependency | It does not, a cycle raises `the activity network contains a cycle` |
| Schedule looks shorter than expected | A predecessor key was misspelled | Rejected at construction as `unknown predecessor` |
| Simulation returns the deterministic answer for everything | Every estimate collapsed to a point | This is correct behaviour, and it is the negative control |
| Bias reported as near zero | Network is a chain with no merges | Also correct: with no merges there is no merge bias, only the skew of the marginals |

The last row is the useful diagnostic. If a real network shows almost no gap
between its deterministic date and its P50, that is not a clean bill of health;
it means the schedule has no parallel structure, which is its own finding.

### Reproducing

```
pip install -e ".[dev]"
pytest                 # 157 tests
ruff check .
schedrisk case         # the argument, printed
schedrisk study        # the four experiments
schedrisk all          # rewrites reports/ and artifacts/
```

Fixed seed throughout. On the same NumPy version the reports come out
byte-identical; across NumPy versions the generator is stable but SciPy's Beta
inversion may differ in the last decimal places, which moves reported days by
less than 0.01.
