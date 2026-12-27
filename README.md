# Supply Chain Risk & Strategy — Supplier Selection

**Business question:** How should an Austrian electronics manufacturer shortlist suppliers when landed cost, delivery speed, reliability, recovery capability and national logistics performance compete?

An AHP–TOPSIS decision-support case study, implemented with **Python and SQLite**. Supplier A–E are fictional alternatives, while their country context is taken from the World Bank's published 2023 Logistics Performance Index (LPI). The scenario is independent of any employer or academic submission.

[**Explore the interactive decision dashboard**](https://mansooremahjoobian-arch.github.io/projects/supply-chain.html)

## Decision matrix

| Supplier | Country | Landed cost (€/unit) ↓ | Lead time (days) ↓ | OTIF (%) ↑ | Recovery (days) ↓ | 2023 LPI ↑ |
|---|---|---:|---:|---:|---:|---:|
| A | Austria | 118 | 5 | 97 | 4 | 4.0 |
| B | Germany | 110 | 7 | 98 | 5 | 4.0 |
| C | Czechia | 98 | 6 | 95 | 6 | 3.3 |
| D | Hungary | 88 | 9 | 91 | 10 | 3.2 |
| E | Slovakia | 94 | 5 | 94 | 7 | 3.3 |

↓ Lower is preferred; ↑ higher is preferred. **All supplier-level columns are synthetic assumptions; only LPI is real historical public data.** OTIF = on-time, in-full delivery. Recovery time is an assumed number of days needed to resume supply after a disruption; it is not an empirically estimated probability.

## Results

| Rank | Balanced | Cost pressure | Disruption response |
|---:|---|---|---|
| 1 | A · 0.8443 | E · 0.7659 | A · 0.9395 |
| 2 | B · 0.7749 | C · 0.6775 | B · 0.8011 |
| 3 | C · 0.6679 | D · 0.6086 | C · 0.6698 |
| 4 | E · 0.5313 | B · 0.3940 | E · 0.5254 |
| 5 | D · 0.1553 | A · 0.3911 | D · 0.0602 |

The scores are **relative TOPSIS closeness coefficients**, not probabilities, ratings out of 100 or measured supplier risk. Compare ranks within a scenario; different criterion weights change the score scale.

- With balanced criteria, A has the shortest assumed recovery time and shares the highest logistics-context score; A ranks first despite the highest landed cost.
- Under cost pressure, E ranks first: its assumed cost is lower than A's, while delivery time remains five days.
- Under disruption response, A remains the first-ranked option because assumed recovery time receives greater weight.
- Changing only the cost weight from 0% to 80% in five-point steps illustrates ranking sensitivity: A leads through the sampled 35% point, C at sampled 40–55%, and E at sampled 60–80%. The exact transition points were not estimated.

**Decision implication:** shortlist A and E for further due diligence rather than automatically awarding a contract to the highest score. Check mandatory qualifications (quality, capacity, regulatory compliance, ownership/financial stability) and evaluate a secondary-sourcing strategy separately. This model does not optimize purchase allocations or estimate real disruption costs.

## Method

1. **SQL:** Join synthetic supplier data to published national LPI on standardized country codes. Validate rows and criterion ranges.
2. **AHP:** Build a reciprocal pairwise-comparison matrix for each scenario. Calculate its principal eigenvector, normalize priorities to sum to one, and check the consistency ratio (CR = CI / RI).
3. **TOPSIS:** Vector-normalize each criterion across alternatives, apply the AHP weights, then calculate each supplier's Euclidean distance from the best and worst ideal points. The closeness coefficient is D− / (D+ + D−), ranked from high to low.
4. **Sensitivity:** Vary the landed-cost weight on a fixed grid, redistributing all other balanced weights proportionally.

| AHP criterion | Balanced | Cost pressure | Disruption response |
|---|---:|---:|---:|
| Landed cost | 18.4% | 59.2% | 9.0% |
| Lead time | 10.9% | 14.0% | 15.4% |
| OTIF | 31.9% | 14.0% | 25.3% |
| Recovery time | 31.9% | 8.0% | 44.7% |
| LPI | 6.8% | 4.9% | 5.5% |
| Consistency ratio | 0.0081 | 0.0102 | 0.0076 |

Percentages are rounded for display. All three hypothetical pairwise matrices are below the conventional 0.10 CR review threshold; consistency does **not** make assumptions empirically valid.

## Reproduce the analysis

Python 3.10+; no third-party packages required.

```bash
python analyze.py
python -m unittest discover -s tests -v
```

| Path | Purpose |
|---|---|
| [data/](data/) | Assumptions, LPI values, criteria, pairwise judgments and provenance |
| [sql/decision_matrix.sql](sql/decision_matrix.sql) | Supplier-country join |
| [analyze.py](analyze.py) | AHP, TOPSIS, consistency, ranking and sensitivity implementation |
| [outputs/weights.csv](outputs/weights.csv) | AHP priorities |
| [outputs/consistency.csv](outputs/consistency.csv) | Eigenvalue, CI and CR |
| [outputs/rankings.csv](outputs/rankings.csv) | All scenario rankings and ideal distances |
| [outputs/cost_sensitivity.csv](outputs/cost_sensitivity.csv) | Weight grid, with all five alternatives |
| [outputs/dashboard.json](outputs/dashboard.json) | Machine-readable visualization inputs |
| tests/ | Four automated tests for AHP, TOPSIS, input validation and case outputs |

## Limitations

This is an illustrative MCDA model, not an actual procurement recommendation. No supplier data were collected, and no interviews informed the pairwise judgments. Country-level LPI captures logistics perceptions, not supplier quality, disruption probability or geopolitical risk; its 2023 snapshot may be stale. Criteria may overlap (e.g., lead time and OTIF). Alternative sets, normalization, weights and data errors can change TOPSIS ranks. Supplier qualification, demand, capacity, purchasing volumes, contractual terms and correlations have not been modeled. Test assumptions, collect real evidence and add risk/cost constraints before using the framework in an operational decision.

## References

- World Bank (2023), *Connecting to Compete 2023: Trade Logistics in an Uncertain Global Economy*, Appendix 1. [Report](https://lpi.worldbank.org/sites/default/files/2023-04/LPI_2023_report.pdf) · [LPI data catalog](https://datacatalog.worldbank.org/search/dataset/0038649/logistics-performance-index). Data license CC BY 4.0. See [data provenance](data/README.md).
- Saaty, T. L. (2008). Decision making with the analytic hierarchy process. *International Journal of Services Sciences*, 1(1), 83–98. DOI: 10.1504/IJSSCI.2008.017590.
- Hwang, C.-L., Yoon, K. (1981). *Multiple Attribute Decision Making: Methods and Applications*. Springer. DOI: 10.1007/978-3-642-48318-9.
