import os
from datetime import date
from io import BytesIO

import numpy as np
import pandas as pd
import pytest
from sqlalchemy.exc import IntegrityError

from qt import analytics as a
from qt import db
from qt.generate import BASE_END, ROOT, generate


@pytest.fixture(scope="module")
def data():
    t = generate()
    d = t["inspection"]
    for table in ["sample_group", "machine", "technician", "work_order", "supplier"]:
        d = d.merge(t[table], validate="many_to_one")
    d["copq"] = d.material + d.labour + d.retest
    return a.clean(d)


def test_reproducible_files():
    for name, frame in generate().items():
        assert (
            frame.to_csv(index=False, lineterminator="\n")
            == (ROOT / "data" / f"{name}.csv").read_text()
        )


def test_volume(data):
    assert (
        len(data),
        data.day.nunique(),
        data.group_id.nunique(),
        data.order_id.nunique(),
    ) == (10000, 90, 2000, 20)
    assert (data.failed.sum(), data.scrap.sum(), data.rework.sum(), data.copq.sum()) == (
        480,
        144,
        336,
        360286,
    )
    assert data.failed.mean() == 0.048
    assert (~data.failed).mean() == 0.952
    assert a.pareto(data).iloc[0].units == 159
    assert a.pareto(data).share.iloc[-1] == 1


@pytest.mark.parametrize(
    "column,value",
    [
        ("diameter", -1),
        ("shaft_length", np.inf),
        ("copq", -1),
        ("machine", " "),
        ("defect", "Unknown"),
        ("inspection_id", 2),
    ],
)
def test_invalid(data, column, value):
    d = data.copy()
    d.loc[0, column] = value
    with pytest.raises(ValueError):
        a.clean(d)


def test_duplicate(data):
    assert len(a.clean(pd.concat([data, data.iloc[:1]]))) == 10000


def test_capability(data):
    d = data.iloc[:500].copy()
    d["machine"] = "single"
    d["diameter"] = np.tile([24.99, 25, 25.01, 25.02, 25.03], 100)
    c = a.capability(d)
    assert c["Cp"] == pytest.approx(0.1 * 2.326 / (6 * 0.04))
    assert c["Cpk"] == pytest.approx(0.04 * 2.326 / (3 * 0.04))
    assert c["Pp"] == pytest.approx(0.1 / (6 * np.std(d.diameter, ddof=1)))
    assert c["Ppk"] == pytest.approx(0.8 * c["Pp"])
    with pytest.raises(ValueError):
        a.capability(d.iloc[:100])
    with pytest.raises(ValueError):
        a.capability(data)


def test_frozen_limits(data):
    d = data[data.machine == "CNC-03"].copy()
    tables = a.control(d)
    baseline = d[d.day < BASE_END]
    r = baseline.groupby("group_id").diameter.apply(np.ptp).mean()
    assert tables["mean"].upper.iloc[0] == pytest.approx(baseline.diameter.mean() + 0.577 * r)
    assert tables["spread"].upper.iloc[0] == pytest.approx(2.114 * r)
    d.loc[d.day >= BASE_END, "diameter"] += 1
    assert a.control(d)["mean"].upper.equals(tables["mean"].upper)
    p = tables["rate"]
    assert p.units.nunique() > 1
    assert p.center.iloc[0] == pytest.approx(baseline.failed.mean())
    assert p.lower.ge(0).all() and p.upper.le(1).all()
    assert (p.upper == p.center + 3 * np.sqrt(p.center * (1 - p.center) / p.units)).all()


def test_deadline():
    t = generate()["capa"]
    assert a.overdue(t, date(2025, 3, 28)).sum() == 0
    assert a.overdue(t, date(2025, 3, 31)).sum() == 1
    t.loc[0, "status"] = "Effective"
    assert not a.overdue(t, date(2025, 3, 31)).any()


def test_cost_and_time():
    t = generate()["milestone"]
    t["scrap"] = 4
    t["rework"] = 1
    s = a.schedule(t)
    assert s.scenario_days.dropna().tolist() == [1, 1, 1]
    assert (s.variance_days > 0).sum() == 11
    assert s.actual_finish.count() == 36
    assert s.loc[s.actual_finish.notna(), "scenario_days"].isna().all()


def test_safe_excel():
    from openpyxl import load_workbook

    payload = a.workbook({"test": pd.DataFrame({"x": ["=1+1"]})})
    assert load_workbook(BytesIO(payload))["test"]["A2"].data_type == "s"


@pytest.mark.skipif(
    os.getenv("DB_NAME") != "qualitrack_test",
    reason="Use an isolated qualitrack_test database",
)
def test_mysql():
    e = db.connect()
    db.initialize(e)
    db.initialize(e)
    d = a.clean(db.facts(e))
    assert len(d) == 10000 and d.copq.sum() == 360286
    s = a.schedule(db.read(e, db.sql("exposure")))
    assert s.drop_duplicates("order_id").loss_inr.sum() == 360286
    assert s.scenario_days.dropna().tolist() == [4, 2, 2]
    db.add_case(e, "Length", "Method", "Check O'Brien", ["unknown"] * 5, "pending", "Untested")
    case = int(db.read(e, "SELECT MAX(case_id) AS id FROM investigation").id.item())
    v = dict(
        case_id=case,
        action_text="Confirm operator's note",
        owner="QA",
        due_date=date.today(),
        status="Open",
        verification="",
        reviewer="",
        reviewed_on=None,
    )
    db.save(e, v)
    key = int(
        db.read(
            e, "SELECT action_id FROM capa WHERE case_id=:case", case=case
        ).action_id.item()
    )
    v["status"] = "Effective"
    with pytest.raises(ValueError):
        db.save(e, v, key, 1)
    v.update(verification="Test sample only", reviewer="reviewer", reviewed_on=date.today())
    db.save(e, v, key, 1)
    with pytest.raises(ValueError):
        db.save(e, v, key, 1)
    assert (
        db.read(e, "SELECT status FROM capa WHERE action_id=:id", id=key).status.item()
        == "Effective"
    )
    db.delete(e, key, 2)
    with pytest.raises(ValueError):
        db.delete(e, key, 2)
    with pytest.raises(IntegrityError):
        db.save(e, dict(v, case_id=-1))
