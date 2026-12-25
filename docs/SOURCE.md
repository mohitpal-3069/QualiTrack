# Steel Plates Faults — provenance

M. Buscema, S. Terzi and W. Tastle (2010). [Steel Plates Faults](https://doi.org/10.24432/C5J88N). UCI Machine Learning Repository, dataset 198. Distributed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Retain this credit and indicate changes when sharing derivatives.

[Dataset description](https://archive.ics.uci.edu/dataset/198/steel+plates+faults) · [Original ZIP](https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip)

The project uses the UCI release directly. The archive contains Faults.NNA and Faults27x7_var. The SHA-256 of the downloaded archive is cb8eb9859198b63f053e443513036b401746fa517ef58bd17c846c6741c93919. The loader checks this pinned digest before parsing. This detects changes relative to our copy. It does not independently certify measurement accuracy.

## Transformations

The loader reads all 1,941 tab-separated observations, checks for missing fields and validates exactly one active fault and one active steel type per row. It preserves 27 predictors including both grade indicators. Seven one-hot fault flags become one readable label. The source spelling K_Scatch is displayed as K Scratch. Grade is decoded as A300 or A400. source_row is the one-based position in Faults.NNA, without any chronological or plate-identity meaning. No records are added, imputed or discarded. Field names and values remain in source units. The CSV is an adapted extract. Excel includes attribution and derived summaries.

## Optional MySQL 8.0 copy

Use a fresh database or a new table in the existing installation. Configure the environment using .env.example. For one-time import use an account with CREATE, ALTER, INDEX, INSERT and SELECT on the target schema. The simulation loader is locked after simulation setup and lacks ALTER and INDEX. Use a separate provisioning account. The importer refuses to overwrite an existing uci_plate_fault table.

```bash
python -m qt.load_steel
```

Switch to a read-only account with SELECT on uci_plate_fault. Then launch with the environment variable STEEL_STORAGE set to mysql.

```bash
STEEL_STORAGE=mysql python -m streamlit run app.py --server.address=127.0.0.1
```

The table holds the decoded public extract with source_row as its primary key and a grade/thickness index. Every SQL read is ordered and compared against the included source snapshot. This fixed-snapshot design is for reproducibility, not a live ingestion service. Audit with the following query.

```sql
SELECT grade, fault, COUNT(*) AS recorded_faults,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY grade), 2) AS within_grade_pct
FROM uci_plate_fault
GROUP BY grade, fault
ORDER BY grade, recorded_faults DESC;
```
