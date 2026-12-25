"""UCI 198, CC BY 4.0. See docs/SOURCE.md."""

import hashlib
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

SOURCE = Path(__file__).resolve().parents[1] / "data" / "uci198.zip"
DIGEST = "cb8eb9859198b63f053e443513036b401746fa517ef58bd17c846c6741c93919"


def load():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Source archive differs from verified UCI snapshot.")
    with ZipFile(SOURCE) as z:
        names = z.read("Faults27x7_var").decode().splitlines()
        d = pd.read_csv(z.open("Faults.NNA"), sep="\t", names=names)
    labels = d.iloc[:, 27:]
    grades = d[["TypeOfSteel_A300", "TypeOfSteel_A400"]]
    if d.shape != (1941, 34) or d.isna().any().any():
        raise ValueError("Unexpected UCI shape or missing values.")
    for flags in [labels, grades]:
        if not flags.isin([0, 1]).all().all() or not flags.sum(axis=1).eq(1).all():
            raise ValueError("Invalid class indicators.")
    out = d.iloc[:, :27].copy()
    out.insert(0, "grade", grades.idxmax(axis=1).str[-4:])
    out.insert(
        0,
        "fault",
        labels.idxmax(axis=1).replace({"K_Scatch": "K_Scratch"}).str.replace("_", " "),
    )
    out.insert(0, "source_row", d.index + 1)
    return out


def mix(d):
    a = d.groupby("fault").size().sort_values(ascending=False).rename("records").reset_index()
    a["share"] = a.records / len(d)
    a["cumulative"] = a.share.cumsum()
    return a


if __name__ == "__main__":
    load().to_csv(SOURCE.with_name("steel_faults.csv"), index=False)


def sql_snapshot(engine):
    """Require exact agreement with the archive before serving the SQL copy."""
    from qt.db import read

    observed = read(engine, "SELECT * FROM uci_plate_fault ORDER BY source_row")
    try:
        pd.testing.assert_frame_equal(observed, load(), check_dtype=False, check_exact=True)
    except AssertionError as exc:
        raise ValueError("MySQL rows differ from the published UCI snapshot.") from exc
    return observed
