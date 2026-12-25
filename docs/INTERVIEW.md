# Public data interview questions

**What did you analyse?** I used the original UCI Steel Plates Faults archive. I validated 1,941 records, decoded seven binary labels into one fault category and built filters for two steel types and plate thickness. The original order lets a reviewer trace every reported record to the archive.

**What is your strongest finding?** K Scratch appears in 390 of 1,164 A400 fault records versus 1 of 777 A300 fault records. These percentages describe the mix of documented faults. The total number of inspected plates in each group is unknown.

**What would you recommend?** Ask QA to examine the broad Other Faults category first. For scratches, request images and lot history, compare matched thickness ranges and check whether the two groups were sampled differently. Request all inspected units before comparing actual defect rates.

**Why separate the simulation?** Time-ordered measurements, acceptance criteria, cost records and activity dependencies are missing. Generating them would create assumptions. The second workflow allows a separate demonstration of project controls without attributing those assumptions to the public source.

---

# Synthetic shaft simulation interview preparation

## A short opening

“I built a portfolio case study for a project manager deciding which quality problems deserve attention. I simulated 10,000 shaft inspections, validated them in Python and reconciled the totals in MySQL. Surface marks were the most frequent problem, while diameter defects cost more. I connected those findings to milestone scenarios and corrective actions. Before changing the delivery plan, I would ask production for remaining work and the planner for actual float.”

Use this as a starting point. Explain the parts you implemented or reviewed personally, including any AI assistance. The company name describes the target role. Never present this as a client engagement.

## Five-minute demonstration

1. Open Executive overview. Define FPY and show that 9,520 passes + 144 scrap + 336 rework = 10,000. One shaft has one first inspection.
2. Compare machines in Performance. CNC-03 has 153 failures out of 2,500, or 6.12%. CNC-04 has the highest total loss at ₹105,384. Ask how much of that is scrap.
3. In Process control, select CNC-03. Inspect the range chart first and then the mean chart. Call out the provisional limits. The generator deliberately shifts diameter for part of the quarter. Real evidence would require gauge and production records.
4. Open Root cause and hover over the fishbone. Follow a hypothesis into an investigation and assign an action. Use a test database when demonstrating writes.
5. In Project controls, inspect PO 4117. Increase recovery capacity and explain why the stress-test date moves while actual and planned dates stay fixed. Finish with the exported management workbook.

## Read the code in this order

| File | Plain-language explanation | Check yourself |
|---|---|---|
| qt/generate.py | A seeded random number generator repeats the same draws. A loop creates 2,000 groups and five units per group. The group carries time, order, machine, shift and operator. | Change the seed in a scratch session. Which exact test totals would change? |
| sql/schema.sql | Primary keys distinguish rows. Foreign keys stop orphaned references. CHECK constraints reject invalid states. | Why should an action reference a case rather than repeat its evidence? |
| qt/db.py and sql/facts.sql | A SQLAlchemy engine manages reusable connections. A JOIN combines related rows. Bound parameters send dates separately from SQL text. | Follow one unit to its supplier through the group and order. |
| qt/analytics.py | clean validates inputs. summary groups, counts and divides. control estimates baseline limits. schedule separates observed and assumed dates. | Calculate the rate by hand before trusting a chart. |
| simulation.py and qt/ui.py | Streamlit reruns the script on interaction. A cache holds the quarter. Filters produce a smaller DataFrame. Plotly turns columns into interactive traces. | Why should the CAPA queue refresh more frequently? |
| qt/workflow.py | Forms collect an investigation or action and call a transaction. A revision prevents two editors silently overwriting the same version. | What is lost when a user deletes a record? |
| tests | Pytest checks fixed outputs, deliberately invalid inputs, a controlled numeric example, database writes and widgets. A separate Chromium script exercises downloads. | Which checks require MySQL? |

## Statistical cross-questions

**Why five consecutive parts?** A rational subgroup should reflect short-term variation under similar conditions. The synthetic units share machine, shift, operator and order. Combining different machines can hide shifts or inflate the range. In a plant, validate sequence and sampling frequency with operations.

**How do you read a control chart?** A range is largest minus smallest. The R chart asks whether short-term spread changed. If the spread estimate is unreliable, the mean chart limits are questionable too. X-bar tracks the mean of five diameters. The p-chart tracks failed units divided by inspected units each day. More units usually narrow its limits. Check [the formulas](DESIGN.md#statistical-contract).

**Why freeze the baseline?** Recomputing the limits after a shift can hide the change. January 1–30 provides a reference. CNC-03 has a baseline signal on both its mean and range charts. Keep the evidence, investigate assignable causes and establish a defensible stable baseline before certification. A single signal can occur by chance, particularly across hundreds of points.

**Are specifications and control limits interchangeable?** Specifications reflect engineering acceptance of an individual shaft. Control limits reflect expected process behaviour for a statistic. A stable process can still make unacceptable parts. A subgroup mean can signal while all five shafts remain within specification.

**Explain Cp and Cpk with numbers.** Suppose limits are 24.95 and 25.05 mm, mean 25.01 and within sigma 0.01. Cp = 0.10 / 0.06 = 1.67. Cpk uses the nearer distance of 0.04 divided by 0.03, or 1.33. Off-centering reduces Cpk. Pp and Ppk use all-observation sample spread, which can include drift. CNC-03 has full-quarter Cpk about 0.826 and Ppk about 0.698. These are descriptive because the process changes.

**Why add exact binomial bounds?** When expected daily failures are few, the normal approximation can be poor and counts are discrete. SciPy computes quantiles under the assumed baseline probability. Estimated parameters, dependence and changing mix still matter. For multiple defects per shaft, redesign the defect data model and consider a u-chart for counts per unit.

**What could invalidate a supplier ranking?** Lot size, shift, machine, inspection intensity and product mix can confound a comparison. Start with counts and Wilson intervals. Compare like-for-like strata, consider clustering by order and request independent lots before escalation. A confidence interval alone does not establish causality.

## Business and controls cross-questions

**What does the cost include?** ₹209,763 scrap material + ₹120,283 rework labour + ₹30,240 retest = ₹360,286. Rework excludes scrapped units under these assumptions. Ask finance about overhead, lost capacity, salvage and external failure costs before extending the model.

**What if surface marks fell by 25%?** Their simulated cost is ₹95,511. At constant mix, gross avoidance is ₹23,877.75. Subtracting a ₹5,000 intervention gives ₹18,877.75 hypothetical net benefit. Test a lower reduction and include rollout cost. No saving has been realised.

**How did you estimate delivery exposure?** PO 4117 has 14 scrap and 13 rework units. At assumed rates this is 28 + 6.5 = 34.5 hours. Divide by eight and round up to five calendar days. Deduct one day of assumed float for four exposed days. Verify residual workload, parallel resources and handover constraints. The due date is March 31 and the scenario date is April 4.

**Would you report four days of project delay?** No. Obtain an approved logic-linked programme, status date, calendars, dependencies and current float. Model recovery, rerun critical-path calculations and review changes with the planner. Avoid double counting completed work. Earned-value SV would require earned value minus planned value, both expressed in budget units.

**How would you chair a risk meeting?** Start with unresolved high scores. Gauge calibration backlog scores 4 × 4 = 16. Ask QA to confirm a reference gauge and commit to a review date. Discuss residual risk and triggers. An existing missed milestone is an issue. A future event with uncertain occurrence is a risk.

**Show a 5 Whys example.** Suppose a surface mark appears after transfer. Possible chain — contact with a tray, a damaged liner, wear beyond service life, no inspection interval, and no assigned owner. Check photos, batch trace, liner condition and maintenance records at each step. Reject unsupported branches. This is an illustrative chain. The six branches cover machine, method, material, people, measurement and environment.

**How would you verify CAPA?** Define an owner, deadline, baseline defect measure, minimum volume, review period and acceptance criterion before the trial. Compare equivalent lots after the change. Check for cost or safety trade-offs. Record reviewer and measured evidence. Reopen or follow up if ineffective. The app records the judgement without independently validating it.

## Technical challenges

**Why use a CTE and window function?** The CTE sums inspection losses once per order. DENSE_RANK ranks order losses within each gate type while preserving ties. A join to two gates repeats the cost twice. For the portfolio total use the inspection table or a single row per order. SUM(DISTINCT cost) would incorrectly merge different orders with equal costs.

**Why bind values?** A bound value such as an owner's name is passed as data. It cannot change the structure of a statement. Keep identifiers fixed or allowlisted. Restrict grants, rotate credentials and verify remote server certificates.

**How do you prove reproducibility?** Recreate the CSVs from the pinned environment and seed, compare them to fixtures, then run the audit query and tests. A fixed seed makes results repeatable. It says nothing about real-world representativeness.

**What would you improve first?** For project delivery, capture actual outstanding recovery hours and link activities to a schedule. For quality assurance, add gauge repeatability and reproducibility studies and second-pass outcomes. For deployment, prioritise identity, role controls, audit history and backups. For analytics at scale, measure query plans, aggregate in SQL and cache by filter scope.

## Practice exercise

Without opening the dashboard, write a SQL query grouping first inspections by machine. Predict which machine leads by rate and which by cost. Compare with the UI, explain the different priorities and name one additional piece of evidence you would request. Finish with a concise decision, owner and review date.
