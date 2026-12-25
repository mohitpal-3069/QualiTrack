# Public data résumé bullets

- Built an interactive Streamlit and Plotly dashboard analysing 1,941 published UCI steel plate fault records across seven classes and 27 features.
- Implemented a Python and Pandas validation pipeline with archive integrity checks, one-hot label validation and row-level reconciliation against MySQL 8.0.
- Developed Pareto analysis, steel-type comparisons and filtered CSV and Excel reporting, identifying 673 records in the broad Other Faults category for classification review.

Use the following alternatives only when discussing the separately generated case.

# QualiTrack — portfolio résumé bullets

Use these under Projects and retain the synthetic-data qualification. Describe only work you can explain and defend.

- Built a Python, MySQL 8.0 and Streamlit quality dashboard for 10,000 synthetic steel shaft inspections across 90 days, reconciling 95.2% first-pass yield and 480 failed units using SQL and Pandas.
- Implemented X-bar, R and p control charts, Pareto analysis and Cp, Cpk, Pp and Ppk calculations across 2,000 five-unit subgroups using NumPy, SciPy and Plotly.
- Integrated ₹360,286 in simulated internal failure costs with 20 production orders, 40 milestones, a probability-impact risk matrix and a persistent SQLAlchemy CAPA register, validated through a 19-test Pytest suite.

## Evidence

The audit query in sql/audit.sql verifies accepted, reworked and scrapped units, costs, days, groups and milestones. The generator and tests/test_system.py verify order counts, baseline constants, capability arithmetic and the delivery scenario. The Streamlit tests cover filter reset and form changes. Run the isolated MySQL tests as described in SETUP.md to reproduce all 19 passes. No ATS score, hiring result, realised saving or client outcome has been verified.
