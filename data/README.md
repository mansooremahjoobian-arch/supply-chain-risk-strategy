# Data provenance

This example is a fictional procurement decision for an Austrian electronics manufacturer. The supplier labels A–E do not refer to real companies. No employer, customer or confidential data was used.

| File | Provenance |
|---|---|
| suppliers.csv | Invented supplier quotes and performance assumptions. These are not country averages, real quotes, forecasts or historical supplier measurements. |
| lpi_2023.csv | Five published national overall Logistics Performance Index scores, manually transcribed from World Bank, *Connecting to Compete 2023: Trade Logistics in an Uncertain Global Economy*, Appendix 1 [report](https://lpi.worldbank.org/sites/default/files/2023-04/LPI_2023_report.pdf). The [World Bank LPI dataset](https://datacatalog.worldbank.org/search/dataset/0038649/logistics-performance-index) is CC BY 4.0. Slovakia appears as Slovak Republic in the report. Values are preserved at the published one-decimal precision. Country names/codes were standardized for the join. |
| criteria.csv | Criterion definitions, direction (cost or benefit), unit and provenance. |
| pairwise.csv | Illustrative analyst-authored pairwise AHP judgments for three hypothetical priorities. Not based on a real panel or interview. |

The World Bank LPI reflects national logistics perceptions and is not a supplier-level reliability score or a geopolitical-risk index. The scores are historical, from 2023, not current country conditions. In a real sourcing decision, refresh country indicators and obtain verified supplier quotations, operational performance, capacity, financial health, compliance documentation and disruption assessments.
