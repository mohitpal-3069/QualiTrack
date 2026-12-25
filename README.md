# QualiTrack – Steel plate fault analysis

Which recorded faults warrant closer investigation? Explore 1,941 published fault observations from the [UCI Machine Learning Repository](https://doi.org/10.24432/C5J88N). The default app uses the original Steel Plates Faults archive. Each row describes a fault, and several faults could come from one plate.

![Steel fault dashboard](docs/steel.png)

## Start in Python 3.12

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest tests/test_steel.py -q
python -m streamlit run app.py --server.address=127.0.0.1
```

Use .venv\Scripts\Activate.ps1 in Windows PowerShell. The published data ships with the project. No account or database is needed for the default view. [Source, license and optional MySQL setup](docs/SOURCE.md).

## What the data supports

Filter by steel type and plate thickness. Compare the Pareto curve with the mix within each steel type, inspect any of the 27 features and download the filtered rows or a four-sheet Excel report.

| Observation | Decision to explore |
|---|---|
| Other Faults accounts for 673 records (34.7%) | Review a sample of this broad class before assigning a single intervention. |
| 390 of the 391 K Scratch records are A400 | Ask for sampling criteria, lot traceability, grade volumes and handling records. |
| 172 of the 190 Z Scratch records are A300 | Check whether the classification and inspection procedures differed between production streams. |

These are proportions among recorded faults. Calculating incidence or first-pass yield requires the full inspected population. The dataset provides no production timeline, verified causes, supplier identifiers, financial outcomes, control subgroups or engineering tolerances.

## Two independent workflows

- **Public data** runs from app.py. The raw archive is data/uci198.zip. The decoded CSV is data/steel_faults.csv. Run python -m qt.steel to regenerate it. The real-data view never joins to simulated tables.
- **Synthetic project controls** runs from simulation.py. The [original case study](SIMULATION.md) uses 10,000 generated shaft inspections for SPC, finance, scheduling, risks and CAPA. All other CSVs in data belong to that case. The [simulation setup](docs/SETUP.md), original screenshots and original statistical examples describe this separate scenario.

See [interview notes](docs/INTERVIEW.md) and [résumé bullets](docs/RESUME.md). This is an independent portfolio project with no client affiliation or operational savings claims.
