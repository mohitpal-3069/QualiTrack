"""Generate the complete fictional Q1 2025 factory snapshot."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
AS_OF = pd.Timestamp("2025-03-31")
BASE_END = pd.Timestamp("2025-01-31")
CATEGORIES = [
    "Machine",
    "Method",
    "Material",
    "Manpower",
    "Measurement",
    "Mother Nature",
]
DEFECTS = ["Diameter", "Length", "Surface marks", "Burr", "Inclusion", "Runout"]


def frame(columns, rows):
    return pd.DataFrame(rows, columns=columns.split())


def generate(seed=2025):
    rng = np.random.default_rng(seed)
    tables = {}
    tables["supplier"] = frame(
        "supplier_id supplier",
        enumerate(["Aster Steel", "North Forge", "Delta Metals", "Vale Alloy"], 1),
    )
    tables["machine"] = frame("machine_id machine", [(i, f"CNC-0{i}") for i in range(1, 5)])
    tables["technician"] = frame(
        "operator_id operator_code", [(i, f"OP-{i:02}") for i in range(1, 13)]
    )
    tables["work_order"] = frame(
        "order_id supplier_id",
        [(4100 + i, 1 + (i * 3 + i // 5) % 4) for i in range(20)],
    )
    groups, parts = [], []
    for i in range(2000):
        day = i * 90 // 2000
        slot = i - (day * 2000 + 89) // 90
        stamp = pd.Timestamp("2025-01-01") + pd.Timedelta(days=day, minutes=slot * 62)
        shift = stamp.hour // 8
        machine = i % 4 + 1
        order = 4100 + i // 100
        supplier = tables["work_order"].iloc[order - 4100].supplier_id
        groups.append(
            (
                i + 1,
                stamp,
                order,
                machine,
                shift * 4 + (machine + day) % 4 + 1,
                ["Night", "Day", "Evening"][shift],
            )
        )
        offset = (machine - 2.5) * 0.001 + (0.028 if machine == 3 and 48 <= day <= 64 else 0)
        for j in range(5):
            diameter = round(rng.normal(25 + offset, 0.018 if machine != 4 else 0.020), 4)
            length = round(rng.normal(150, 0.065), 3)
            defect = "None"
            if not 24.95 <= diameter <= 25.05:
                defect = "Diameter"
            elif not 149.8 <= length <= 150.2:
                defect = "Length"
            elif rng.random() < 0.025 + 0.022 * (supplier == 3) + 0.012 * (shift == 0):
                defect = rng.choice(DEFECTS[2:], p=[0.48, 0.29, 0.14, 0.09])
            outcome = "Pass"
            material = labour = retest = 0
            if defect != "None":
                if (
                    diameter < 24.95
                    or length < 149.8
                    or defect == "Inclusion"
                    or rng.random() < 0.13
                ):
                    outcome = "Scrap"
                    material = int(rng.integers(1250, 1651))
                else:
                    outcome = "Rework"
                    labour = int(rng.integers(240, 481))
                    retest = 90
            parts.append(
                (
                    5 * i + j + 1,
                    i + 1,
                    diameter,
                    length,
                    defect,
                    outcome,
                    material,
                    labour,
                    retest,
                )
            )
    tables["sample_group"] = frame(
        "group_id sampled_at order_id machine_id operator_id shift_name", groups
    )
    tables["inspection"] = frame(
        "inspection_id group_id diameter shaft_length defect disposition material labour retest",
        parts,
    )
    gates = []
    for i, g in tables["sample_group"].groupby("order_id"):
        end = g.sampled_at.max().normalize()
        start = end + pd.Timedelta(days=1)
        for k, stage in enumerate(["Release", "Dispatch"]):
            due = end + pd.Timedelta(days=3 + 6 * k)
            actual = due + pd.Timedelta(days=int(rng.choice([-1, 0, 0, 0, 1, 2])))
            gates.append(
                (
                    len(gates) + 1,
                    i,
                    stage,
                    start,
                    due,
                    actual if actual <= AS_OF else None,
                )
            )
            start = due + pd.Timedelta(days=1)
    tables["milestone"] = frame(
        "milestone_id order_id stage planned_start planned_finish actual_finish", gates
    )
    tables["risk"] = frame(
        "risk_id milestone_id threat likelihood impact owner response",
        [
            (
                1,
                39,
                "Gauge calibration backlog",
                4,
                4,
                "QA lead",
                "Reserve reference gauge",
            ),
            (
                2,
                40,
                "Carrier availability",
                3,
                5,
                "Logistics",
                "Confirm backup carrier",
            ),
            (
                3,
                38,
                "Release documents incomplete",
                3,
                3,
                "Planner",
                "Check certificates before dispatch",
            ),
            (
                4,
                39,
                "Replacement stock shortage",
                2,
                5,
                "Buyer",
                "Check buffer inventory",
            ),
            (
                5,
                40,
                "Packaging damage",
                2,
                2,
                "Stores",
                "Inspect crates before loading",
            ),
        ],
    )
    ideas = [
        "Tool wear",
        "Deburring sequence",
        "Billet scale",
        "Handling practice",
        "Gauge bias",
        "Coolant temperature",
    ]
    tables["investigation"] = frame(
        "case_id defect category hypothesis whys evidence assessment",
        [
            (
                i + 1,
                "Surface marks",
                c,
                ideas[i],
                "[]",
                "Pending shop-floor check",
                "Untested",
            )
            for i, c in enumerate(CATEGORIES)
        ],
    )
    tables["capa"] = frame(
        "action_id case_id action_text owner due_date status verification reviewer reviewed_on",
        [
            (
                1,
                1,
                "Audit insert change logs",
                "QA lead",
                "2025-03-28",
                "In progress",
                "",
                "",
                None,
            ),
            (
                2,
                3,
                "Trace incoming batch certificates",
                "Buyer",
                "2025-04-04",
                "Open",
                "",
                "",
                None,
            ),
        ],
    )
    return tables


if __name__ == "__main__":
    for name, df in generate().items():
        df.to_csv(ROOT / "data" / f"{name}.csv", index=False)
