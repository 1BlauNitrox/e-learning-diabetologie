# Comparison of graph versions

Results of the [metric](metric.md) per graph version on the question set [`prototype/metric/ketonkoerper.json`](../../prototype/metric/ketonkoerper.json). v2 is scored in [#31](https://github.com/1BlauNitrox/e-learning-diabetologie/issues/31); v1 follows in [#25](https://github.com/1BlauNitrox/e-learning-diabetologie/issues/25).

Queries and adapter of a version are in `prototype/metric/<version>/`, its full results in `results.json` there. The common set uses the slides 3.3 and 4.1.

## Scorecard

| Part | Figure | Measures | v1 | v2 |
|---|---|---|---|---|
| A | Answerable questions | Model | | 36 of 44 |
| A | Mean recall, precision and F1 (common set, 18 questions) | Content | | 0.84 / 0.66 / 0.71 |
| A | Mean recall, precision and F1 (full set) | Content | | 0.64 / 0.59 / 0.60 |
| B | Negative questions with an empty result | Content | | 11 of 11 (common set: 5 of 5) |
| C | Facts passing Stage 1 / Stage 2 | Content | | 116 / 116 of 116 |
| C | Sample: supported / partially / not supported; agreement | Content | | pending |
| Reported | Nodes / edges; nodes without function | Model | | 344 / 785; 87 |
| Reported | Unmappable passages | Model | | 46 |
| Reported | Mean context size, mean hops | Model | | 4.1, 1.6 |

v2 does not qualify yet: Stage 3 is pending. All other thresholds hold.

## v2

### Per question

Cause of every F1 below 1:

| Cause | Meaning |
|---|---|
| Query | The graph holds the answer; the query returns more or less |
| Name | The graph holds the answer under a name that is neither the reference name nor a variant |
| Mapping | v2 could express the answer, but the graph does not hold it |
| Model | v2 cannot express the answer; not answerable questions name the reason in `queries.cypher` |
| Reference | The source states more than the reference answer lists |
| Source | The source is ambiguous; the question is marked `ambiguous` |

| ID | Level | Recall | Precision | F1 | Context size | Mean hops | Cause |
|---|---|---|---|---|---|---|---|
| Q01 | structure | 1.00 | 0.75 | 0.86 | 4 | 1.00 | Query |
| Q02 | cross_layer | 1.00 | 1.00 | 1.00 | 12 | 1.00 |  |
| Q03 | cross_layer | 1.00 | 1.00 | 1.00 | 1 | 1.00 |  |
| Q04 | content_direct | 1.00 | 1.00 | 1.00 | 2 | 2.00 |  |
| Q05 | content_direct | 0.75 | 1.00 | 0.86 | 3 | 2.00 | Source |
| Q06 | content_direct | 1.00 | 1.00 | 1.00 | 1 | 1.50 |  |
| Q07 | content_direct | 1.00 | 1.00 | 1.00 | 1 | 1.00 |  |
| Q08 | content_multi_step | 1.00 | 1.00 | 1.00 | 2 | 2.50 |  |
| Q09 | content_direct | 1.00 | 0.50 | 0.67 | 9 | 1.40 | Query |
| Q10 | content_direct | 0.83 | 0.83 | 0.83 | 4 | 1.60 | Model, reference |
| Q11 | content_direct | 1.00 | 1.00 | 1.00 | 1 | 1.00 |  |
| Q12 | content_multi_step | 0.50 | 0.50 | 0.50 | 5 | 2.67 | Name |
| Q13 | content_direct | 0.75 | 1.00 | 0.86 | 3 | 1.33 | Query |
| Q14 | content_multi_step | 0.75 | 0.38 | 0.50 | 8 | 1.67 | Mapping, query |
| Q15 | content_direct | 0.75 | 0.60 | 0.67 | 5 | 1.67 | Name, reference |
| Q16 | content_multi_step | 0.75 | 0.60 | 0.67 | 5 | 1.67 | Query |
| Q17 (n. a.) | content_direct | 0.00 | 0.00 | 0.00 | 0 |  | Model |
| Q18 (n. a.) | content_direct | 0.00 | 0.00 | 0.00 | 0 |  | Model |
| Q19 | content_direct | 1.00 | 1.00 | 1.00 | 3 | 1.67 |  |
| Q20 | content_direct | 0.67 | 0.67 | 0.67 | 3 | 1.50 | Name |
| Q21 | content_direct | 1.00 | 0.67 | 0.80 | 3 | 2.00 | Reference |
| Q22 | content_direct | 1.00 | 1.00 | 1.00 | 3 | 1.67 |  |
| Q23 (n. a.) | content_direct | 0.00 | 0.00 | 0.00 | 0 |  | Model |
| Q24 | content_direct | 1.00 | 1.00 | 1.00 | 4 | 1.50 |  |
| Q25 | content_direct | 0.50 | 0.25 | 0.33 | 4 | 2.00 | Name, reference |
| Q26 | content_direct | 0.50 | 0.50 | 0.50 | 2 | 1.00 | Model |
| Q27 (n. a.) | content_direct | 0.00 | 0.00 | 0.00 | 0 |  | Model |
| Q28 | content_direct | 1.00 | 0.50 | 0.67 | 4 | 1.50 | Query |
| Q29 | content_direct | 0.75 | 0.43 | 0.55 | 8 | 2.00 | Name, query |
| Q30 | content_direct | 1.00 | 1.00 | 1.00 | 3 | 1.67 |  |
| Q31 | content_direct | 1.00 | 1.00 | 1.00 | 1 | 1.50 |  |
| Q32 | content_direct | 0.75 | 0.75 | 0.75 | 4 | 1.67 | Name |
| Q33 | content_direct | 0.14 | 0.50 | 0.22 | 2 | 2.00 | Mapping |
| Q34 (n. a.) | content_multi_step | 0.00 | 0.00 | 0.00 | 0 |  | Model |
| Q35 | content_direct | 0.80 | 1.00 | 0.89 | 4 | 1.75 | Mapping |
| Q36 (n. a.) | content_direct | 0.00 | 0.00 | 0.00 | 0 |  | Model |
| Q37 (n. a.) | content_direct | 0.00 | 0.00 | 0.00 | 0 |  | Model |
| Q38 | content_direct | 0.33 | 0.14 | 0.20 | 10 | 1.00 | Model |
| Q39 | content_direct | 0.17 | 0.11 | 0.13 | 10 | 1.00 | Model |
| Q40 | content_direct | 0.75 | 0.75 | 0.75 | 4 | 1.67 | Name |
| Q41 | content_multi_step | 0.60 | 0.60 | 0.60 | 5 | 1.67 | Mapping |
| Q42 (n. a.) | content_direct | 0.00 | 0.00 | 0.00 | 0 |  | Model |
| Q43 | content_direct | 0.00 | 0.00 | 0.00 | 0 |  | Mapping |
| Q44 | content_direct | 1.00 | 1.00 | 1.00 | 6 | 1.67 |  |

All 11 negative questions return an empty result. N04 is not answerable like its twin Q18, so its empty result says nothing about v2.

### Causes

**Model (12 questions).** Eight questions are not answerable; the reason of each is in [`queries.cypher`](../../prototype/metric/v2/queries.cypher) and, except for Q17 and Q36, in the v2 log:

- No value on an object (Q17, Q36), see [v2 limits](v2.md#limits-and-open-points).
- No predicate for a share, a preference, a purpose or the course of two values over time (Q18, Q37, Q23, Q42), nor for a property of a measurement (Q27).
- Q34: the first steps of the chain are logged as signature and no_predicate on 1.2.

Three answered questions lose for the same reason: Q38 and Q39 ask for properties of the two tests, which v2 cannot state (log 3.2), so their queries return every statement about the test. Q10 misses "> 6 Stunden" because a duration is text on the edge, not a value constraint. Q26 misses "deutlich erhöhte Blutzuckerwerte" because v2 keeps "deutlich erhöht" as a qualifier of the edge to Blutzucker.

**Mapping (5 questions).** The knowledge check on 1.1 is not extracted (log 1.1), so Q33 finds only Insulinmangel and Q35 misses slide 1.1. The breakdown of ketone bodies is only in a diagram (log 2.3): Q41 finds the conversions of formation, not Acetyl-CoA and the Citratzyklus. Q43 finds nothing: S027 and S028 state the measures but are not linked to the breakdown. Q14 stops at Acetessigsäure, which is a concept of its own next to Acetoacetat (log 2.2).

**Name (7 questions).** The answer is in the graph under another name. The source uses both forms in some cases, e.g. "Kalium-Verlustes" and "Kaliumverlustes":

| Question | Reference | v2 |
|---|---|---|
| Q12 | Spätmahlzeit mit langsam resorbierbaren Kohlenhydraten; mehr Kohlenhydrate | Spätmahlzeit; Erhöhung der Kohlenhydratmenge |
| Q15 | Ausgleich des Kalium-Verlustes | Ausgleich des Kaliumverlustes |
| Q20 | Rückresorption | Rückresorption von Ketonkörpern |
| Q25 | zu wenig Kohlenhydrate | Kohlenhydratmangel |
| Q29 | Stoffwechsel bestimmter Aminosäuren | Aminosäurestoffwechsel |
| Q32 | Ausgleich der Azidose | Azidoseausgleich |
| Q40 | Therapie mit SGLT2-Hemmern | SGLT2-Inhibitor (alias SGLT2-Hemmer) |

The metric matches names and variants only; aliases of a concept are not compared.

**Query (7 questions).** Q01 also returns the chapter start slide, which has no menu number. Q09 also returns interferences without a direction and those that make the test falsely negative. Q13 asks only `MEASURED_IN`; 3.2 states the material as the condition of a `MEASURES` statement. Q14 returns every kind of Ketonkörper. Q16 does not return Ketonkörper, because concepts named in the question are not returned. Q28 also returns Blutzucker, which points to a Ketose under SGLT2-Inhibitoren (5.4). Q29 also counts `CONVERTED_TO` as an origin.

**Reference (4 questions).** The source states answers that the reference does not list: "trotz Korrektur mit Insulin" (Q10, 3.3), the treatment of the underlying disease (Q15, 5.3), "weitere Untersuchungen" (Q21, 5.1) and the Hungerketose at a positive morning test (Q25, 5.2).

**Source.** Q05: 3.2 gives the normal range as "<0,6mmol/l", 4.1 as "Bis 0,6 mmol/l". The query applies the stored constraints, so 0,6 does not hit 3.2.

### Reported figures

- The 87 nodes without function are all structure nodes: 39 slides, 36 segments without a statement, 10 sections, the course and the domain. Every concept takes part in a statement.
- Context size is the mean over the 36 answered Part A questions. Q02 returns the most nodes (12 segments); Q38 and Q39 follow with 10, because their queries collect every statement about a test.

### Open

- Stage 3: both team members judge the 30 facts in [`verdicts.json`](../../prototype/metric/v2/verdicts.json).
- Julius reviews the queries of Q33-Q44, whose reference answers were written by the same person as the queries.
- Name and Reference causes are decided by the team: variants or answers added to the question set, or concept names changed in v2. Model causes become separate issues.
