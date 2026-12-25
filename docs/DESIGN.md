# Architecture and calculation notes

## Data flow

```mermaid
flowchart LR
  Seed[NumPy generator] --> CSV[Ten CSV snapshots]
  Seed --> Loader[SQLAlchemy loader]
  Loader --> SQL[(MySQL 8.0)]
  SQL --> Query[Bound queries and joins]
  Query --> Check[Pandas validation]
  Check --> Stats[SciPy and NumPy analysis]
  Stats --> UI[Streamlit and Plotly]
  UI --> File[CSV and XLSX]
  UI --> Forms[CAPA and evidence forms]
  Forms --> Tx[Validated transaction]
  Tx --> SQL
```

CSV exports and the SQL loader use the same generator. The app never mixes a second CSV data source with the SQL snapshot. Cached inspection and milestone reads expire after five minutes. Registers are queried again on each relevant rerun. One pooled engine serves the app. Values use SQLAlchemy bindings. The SQL filenames and table names come from code, never a user input.

## Entity relationships

```mermaid
erDiagram
  SUPPLIER ||--o{ WORK_ORDER : supplies
  WORK_ORDER ||--o{ SAMPLE_GROUP : contains
  MACHINE ||--o{ SAMPLE_GROUP : produces
  TECHNICIAN ||--o{ SAMPLE_GROUP : operates
  SAMPLE_GROUP ||--|{ INSPECTION : groups
  WORK_ORDER ||--o{ MILESTONE : schedules
  MILESTONE ||--o{ RISK : exposes
  INVESTIGATION ||--o{ CAPA : informs
  SUPPLIER {
    int supplier_id PK
    string supplier UK
  }
  MACHINE {
    int machine_id PK
    string machine UK
  }
  TECHNICIAN {
    int operator_id PK
    string operator_code UK
  }
  WORK_ORDER {
    int order_id PK
    int supplier_id FK
  }
  SAMPLE_GROUP {
    int group_id PK
    datetime sampled_at UK
    int order_id FK
    int machine_id FK
    int operator_id FK
    string shift_name
  }
  INSPECTION {
    int inspection_id PK
    int group_id FK
    decimal diameter
    decimal shaft_length
    string defect
    string disposition
    int material
    int labour
    int retest
  }
  MILESTONE {
    int milestone_id PK
    int order_id FK
    string stage
    date planned_start
    date planned_finish
    date actual_finish
  }
  RISK {
    int risk_id PK
    int milestone_id FK
    int likelihood
    int impact
    string owner
    string response
  }
  INVESTIGATION {
    int case_id PK
    string defect
    string category
    string hypothesis
    json whys
    string evidence
    string assessment
    datetime logged_at
  }
  CAPA {
    int action_id PK
    int case_id FK
    string action_text
    string owner
    date due_date
    string status
    string reviewer
    date reviewed_on
    string verification
    int revision
  }
```

The inspection grain is one unique unit at first inspection. Group metadata belongs to the five-unit sample, supplier to the order and owner to each action or risk. Monetary components are whole INR. Totals, overdue status, variation and risk score are calculated. Each order has one release and one dispatch gate. The investigation track covers a defect category across the plant, without claiming that a particular unit was caused by the hypothesis. Five free-text answers are one ordered JSON document. Use a child table if individual answers need versioning.

The machine/date index supports time slices. The unique sample timestamp supports period reads. The disposition/defect index supports failure queries. The status/date index supports queue queries. MySQL indexes foreign keys. Use EXPLAIN ANALYZE on representative data before adding more indexes. The dashboard loads a small quarter into memory. At larger volumes push predicates and aggregation to SQL, paginate detail and stream exports.

## Simulation contract

- Seed 2025 and pinned NumPy. January 1 to March 31, 2025 inclusive. Local factory time without timezone conversion. One family of 25 mm shafts, 20 orders of 500 units, four machines, four fictional suppliers, twelve operator codes, three eight-hour shifts. Each sample has five simulated consecutive parts, one timestamp, one machine and one operator.
- Diameter uses a machine-specific normal distribution with standard deviation 0.018 mm or 0.020 mm. CNC-03 has a deliberate 0.028 mm offset on zero-based days 48 through 64. Length follows a normal distribution around 150 mm with standard deviation 0.065 mm. This is planted behaviour for detection practice. Generator parameters do not constitute shop-floor evidence.
- Inclusive diameter limits are 24.95 and 25.05 mm. Length limits are 149.8 and 150.2 mm. Diameter failure takes precedence over length. Otherwise a supplier- and shift-dependent draw can assign one additional type. Every rejected unit has exactly one primary defect. Undersize and inclusions are scrapped, plus a random subset of other failures. The remainder require rework. Subsequent inspection results are unknown.
- Trim identifiers and remove exact duplicates. Reject missing, conflicting, non-finite or impossible records, incomplete subgroups, mixed subgroup metadata, mismatched classifications and unreconciled costs. Keep legitimate extreme values. When importing with Pandas, set keep_default_na=False so the literal pass code None stays a string.
- Internal failure COPQ = scrap material (₹1,250–1,650 per unit) + rework labour (₹240–480) + retesting (₹90 per rework). No prevention, normal appraisal, warranty, salvage, taxes or delay penalties. Savings = selected COPQ × assumed reduction fraction − intervention spend. A negative result is possible.

## Statistical contract

| Measure | Calculation and interpretation |
|---|---|
| Defect rate | Failed first inspections divided by all selected units. One primary defect per failed unit. The rolling rate divides rolling sums over the previous seven calendar days including today, using available selected dates. |
| First-pass yield | Accepted without rework divided by units inspected. No claim of final yield. |
| Pareto | Sort primary defect counts descending and divide cumulative counts by all failures in view. |
| Rate intervals | Two-sided Wilson score with z = 1.95996. Treat as approximate under clustering. No multiple-comparison adjustment. |
| SPC baseline | One machine, Jan 1–30. All subsequent points use these unchanged estimates. No iterative exclusions. Limits are provisional if Phase I has signals. |
| R | Subgroup maximum minus minimum. Centre = average baseline range. Limits = 0 and 2.114 × average range for n = 5. |
| X-bar | Subgroup average. Centre = average baseline subgroup mean. Limits = centre ± 0.577 × average baseline range for n = 5. |
| p | Baseline p = total failures / total inspected. Daily limits = p ± 3√[p(1−p)/daily n], clipped to [0,1]. Supplement with SciPy binomial quantiles at 0.00135 and 0.99865 divided by n. Estimated p, low counts, serial dependence and a changing supplier mix limit inference. |
| Signals | Strictly beyond a three-sigma bound. No run rules. The p-chart highlights the approximate normal limits. Dotted curves show discrete reference bounds. |
| Capability | Estimate within sigma as mean subgroup range / 2.326 in the selected capability window. Overall sigma is the sample standard deviation with ddof = 1. Cp = specification width / (6 × within sigma). Cpk = smaller distance from the mean to a specification limit / (3 × within sigma). Pp and Ppk use overall sigma. Use all dimensions including failures. Require a single stream and at least 25 groups. |

The selected capability window can change the indices. It never re-estimates control limits. Capability is descriptive until stability, independence, distribution and gauge suitability are checked. Compare with the [NIST process monitoring handbook](https://www.itl.nist.gov/div898/handbook/pmc/pmc.htm).

## Schedule, risk and actions

The status date is March 31. Completed variance is actual finish minus planned finish in calendar days. Open late days count elapsed days past due. These are date measures, distinct from earned-value schedule variance. The timeline includes the finish day. The exposure query uses a CTE to aggregate failures before joining milestones and DENSE_RANK within each stage. Each order amount appears twice. Sum once per order only.

Open dispatch exposure = max(0, ceiling((2 × scrap + 0.5 × rework) / daily recovery hours) − float days). Default capacity is eight hours per day per order and float is one day. All historical recovery work is assumed outstanding as a stress test. No shared resource levelling, calendars, precedence logic, measured remaining work or critical path. Never sum these days across orders.

Risk likelihood and impact each use ordinal ratings from 1 to 5, from rare to almost certain and minor to severe. Their product is a prioritisation score. Escalate 15 or higher as a demo convention. Owners and responses are fictional. Reassess with the project team before using any ranking.

CAPA requires a linked investigation. The user supplies verification evidence, reviewer and a non-future review date for Effective and Ineffective. Only Effective is resolved. Other non-review states clear verification details on save. The as-of control compares current status against a date, without reconstructing status history. Updates and deletions check the revision column. A failed comparison rejects the change. Deletion is permanent. Preserve an immutable audit trail before regulated use.
