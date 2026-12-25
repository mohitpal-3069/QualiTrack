# QualiTrack – Quality Control & Project Risk Management System

**An industrial engineering and project controls portfolio built around one decision. Which quality issue should a project manager investigate first, and what could it mean for cost and delivery?**

This independent case study uses a fictional steel shaft plant in India. All data is synthetic. The workflow demonstrates reporting, cost control, risk escalation and action ownership relevant to Turner & Townsend GET Project Management and Data or Business Analyst interviews. There is no affiliation, client engagement or production deployment.

![Executive dashboard with quality, cost and schedule indicators](docs/overview.png)

[Setup and deployment](docs/SETUP.md) · [Architecture and ER diagram](docs/DESIGN.md) · [Interview guide](docs/INTERVIEW.md) · [Résumé bullets](docs/RESUME.md)

## Management brief — 31 March 2025

| Question | Reconciled result | Management response |
|---|---|---|
| What passed first time? | 9,520 of 10,000 shafts, or 95.20% FPY | Review the remaining 480 units by disposition. |
| Where is the loss? | 144 scrap and 336 rework units. ₹360,286 total internal failure cost | Focus on scrap material, which accounts for ₹209,763. Confirm the costing assumptions with finance. |
| What should QA check? | Surface marks lead by count at 159. Diameter leads by cost at ₹98,841. | Inspect handling and gauge records, trace lots and compare machine settings before changing the process. |
| Which orders need attention? | 36 of 40 gates complete, 11 late completions. Three dispatches remain open. | Ask the planner how much recovery work remains on PO 4117. Under the default stress test it has four days of exposure. |

Exposure is hypothetical. A signal warrants investigation. No root cause, realised savings, client impact or critical-path delay is established.

## Run locally

Use Python 3.12 and MySQL 8.0.18 or newer in the 8.0 series. Follow [the first-run instructions](docs/SETUP.md) to create the database, generate credentials and seed it. Then run from this directory with the app account configured.

```bash
python -m streamlit run simulation.py --server.address=127.0.0.1
```

The included CSV files are inspectable source snapshots. The application reads MySQL. No live data feed or external API is required.

## Explore the application

| Workspace | What to try |
|---|---|
| [Executive overview](docs/overview.png) | Filter by production date, supplier, shift or machine. Compare daily failures with the weighted seven-day rate. Delivery watch stays plant-wide. |
| [Performance](docs/performance.png) | Rank suppliers, machines, shifts, operators or orders. Inspect sample size, Wilson intervals, distribution and out-of-spec readings. |
| [Process control](docs/control.png) | Select CNC-03. Review R before X-bar, compare provisional baseline and monitoring observations, and inspect the daily p-chart. |
| [Root cause](docs/causes.png) | Examine the Pareto curve, hover over the six fishbone branches, record five answers and an evidence reference. Investigations span the plant. |
| [Cost analysis](docs/cost.png) | Select a defect basket, reduction percentage and implementation cost. Compare a hypothetical benefit against internal failure cost. |
| [Project controls](docs/projects.png) | Change recovery hours and float. Inspect planned bars, actual dates, scenario dates, the risk matrix and owners. |
| [CAPA register](docs/actions.png) | Link an action to an investigation. Edit, verify or explicitly delete it. Set the deadline check to 31 March 2025 to reproduce the historical view. |
| [Reports](docs/reports.png) | Export selected inspection rows as CSV or prepare an Excel workbook with nine worksheets. |

## Repository

- `simulation.py` handles navigation, session controls, caching, read scopes and reports.
- `qt/generate.py` creates ten reproducible tables. `data/` holds the seed exports.
- `qt/db.py` handles SQLAlchemy connections, inserts and version-checked changes.
- `qt/analytics.py` contains validation, statistics, scheduling and workbook generation.
- `qt/ui.py` and `qt/workflow.py` render charts, registers and forms.
- `sql/` contains setup, schema, permissions, reporting queries and independent audit SQL.
- `tests/` contains calculation tests, MySQL integration checks, Streamlit widget tests and browser captures.

## Verification and limits

Validated locally on Python 3.12 and MySQL 8.0.46. See [verification commands](docs/SETUP.md#verification). The full suite includes tests that require a dedicated database. The browser script is run separately.

The first release intentionally models one part type, one primary defect per unit, one quarterly production snapshot and independent orders. Cost rates and risk ratings are assumptions. The schedule and risk register are read-only. Investigations are append-only and CAPA is editable. The system has no identity provider, role-based UI, immutable audit ledger, live ERP connection or certified measurement system. Use fictional information only. Read [the assumptions](docs/DESIGN.md) before describing the results.
