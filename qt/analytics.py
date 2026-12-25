"""Calculations independent of Streamlit and MySQL."""

from io import BytesIO

import numpy as np
import pandas as pd
from scipy.stats import binom, norm

from qt.generate import AS_OF, BASE_END, DEFECTS


def clean(raw):
    d = raw.drop_duplicates().copy()
    for col in [
        "machine",
        "supplier",
        "operator_code",
        "defect",
        "disposition",
        "shift_name",
    ]:
        d[col] = d[col].str.strip()
        if d[col].eq("").any():
            raise ValueError(f"Blank {col}")
    d["sampled_at"] = pd.to_datetime(d.sampled_at)
    nums = ["diameter", "shaft_length", "material", "labour", "retest", "copq"]
    d[nums] = d[nums].apply(pd.to_numeric)
    if (
        d.isna().any().any()
        or d.inspection_id.duplicated().any()
        or not np.isfinite(d[nums]).all().all()
    ):
        raise ValueError("Missing, conflicting or non-finite inspection data")
    if (
        (d[nums] < 0).any().any()
        or (d[nums[:2]] == 0).any().any()
        or not d.copq.eq(d.material + d.labour + d.retest).all()
    ):
        raise ValueError("Invalid dimensions or costs")
    d["failed"] = d.disposition.ne("Pass")
    d["scrap"] = d.disposition.eq("Scrap")
    d["rework"] = d.disposition.eq("Rework")
    diameter_fail = ~d.diameter.between(24.95, 25.05)
    length_fail = ~d.shaft_length.between(149.8, 150.2) & ~diameter_fail
    invalid = diameter_fail | length_fail
    if (
        (invalid & ~d.failed).any()
        or not diameter_fail.eq(d.defect.eq("Diameter")).all()
        or not length_fail.eq(d.defect.eq("Length")).all()
        or not d.scrap.eq(d.material.gt(0)).all()
        or not d.rework.eq((d.labour + d.retest).gt(0)).all()
        or not d.defect.isin(["None", *DEFECTS]).all()
        or not all(
            d.failed.eq(v).all()
            for v in [d.scrap | d.rework, d.defect.ne("None"), d.copq.gt(0)]
        )
    ):
        raise ValueError("Inconsistent defect classification")
    g = d.groupby("group_id")
    if (
        not g.size().eq(5).all()
        or (
            g[
                [
                    "machine",
                    "sampled_at",
                    "operator_code",
                    "order_id",
                    "shift_name",
                    "supplier",
                ]
            ].nunique()
            > 1
        )
        .any()
        .any()
    ):
        raise ValueError("Expected homogeneous subgroups of five")
    d["day"] = d.sampled_at.dt.normalize()
    return d.sort_values(["sampled_at", "inspection_id"])


def summary(d, key):
    a = (
        d.groupby(key)
        .agg(
            units=("failed", "size"),
            failures=("failed", "sum"),
            scrap=("scrap", "sum"),
            rework=("rework", "sum"),
            copq=("copq", "sum"),
        )
        .reset_index()
    )
    a["rate"] = a.failures / a.units
    a["fpy"] = 1 - a.rate
    # Wilson score interval, valid even for zero observed failures.
    z = norm.ppf(0.975)
    center = a.rate + z * z / (2 * a.units)
    half = z * np.sqrt((a.rate * (1 - a.rate) + z * z / (4 * a.units)) / a.units)
    a["low"] = (center - half) / (1 + z * z / a.units)
    a["high"] = (center + half) / (1 + z * z / a.units)
    return a


def pareto(d):
    a = summary(d[d.failed], "defect").sort_values("units", ascending=False)
    a["share"] = a.units.cumsum() / a.units.sum()
    return a


def groups(d):
    return (
        d.groupby(["sampled_at", "group_id"])
        .diameter.agg(mean="mean", spread=lambda s: s.max() - s.min(), n="size")
        .reset_index()
    )


def control(d):
    if d.machine.nunique() != 1:
        raise ValueError("Select one machine")
    g = groups(d)
    b = g[g.sampled_at < BASE_END]
    if len(b) < 25 or not g.n.eq(5).all():
        raise ValueError("Need 25 baseline groups and n = 5")
    x, r = b["mean"].mean(), b.spread.mean()
    if r <= 0:
        raise ValueError("No baseline variation")
    g["phase"] = np.where(g.sampled_at < BASE_END, "Baseline", "Monitor")
    charts = {}
    for col, lo, mid, hi in [
        ("mean", x - 0.577 * r, x, x + 0.577 * r),
        ("spread", 0, r, 2.114 * r),
    ]:
        charts[col] = g.assign(value=g[col], lower=lo, center=mid, upper=hi)
    a = summary(d, "day")
    p = d.loc[d.day < BASE_END, "failed"].mean()
    margin = 3 * np.sqrt(p * (1 - p) / a.units)
    charts["rate"] = a.assign(
        value=a.rate,
        lower=(p - margin).clip(lower=0),
        center=p,
        upper=(p + margin).clip(upper=1),
        exact_upper=binom.ppf(0.99865, a.units, p) / a.units,
        exact_lower=binom.ppf(0.00135, a.units, p) / a.units,
        phase=np.where(a.day < BASE_END, "Baseline", "Monitor"),
    )
    for t in charts.values():
        t["signal"] = (t.value < t.lower) | (t.value > t.upper)
    return charts


def capability(d):
    g = groups(d)
    if len(g) < 25 or not g.n.eq(5).all() or d.machine.nunique() != 1:
        raise ValueError("Use at least 25 complete groups from one machine")
    mean = d.diameter.mean()
    within = g.spread.mean() / 2.326
    overall = d.diameter.std(ddof=1)
    if min(within, overall) <= 0:
        raise ValueError("Zero variation")
    distance = min(25.05 - mean, mean - 24.95)
    return dict(
        Cp=0.1 / (6 * within),
        Cpk=distance / (3 * within),
        Pp=0.1 / (6 * overall),
        Ppk=distance / (3 * overall),
    )


def schedule(raw, capacity=8, buffer=1):
    s = raw.copy()
    for c in ["planned_start", "planned_finish", "actual_finish"]:
        s[c] = pd.to_datetime(s[c])
    s["variance_days"] = (s.actual_finish - s.planned_finish).dt.days
    s["open_late_days"] = (
        (AS_OF - s.planned_finish).dt.days.clip(lower=0).where(s.actual_finish.isna())
    )
    hours = s.scrap * 2 + s.rework * 0.5
    s["scenario_days"] = (
        (np.ceil(hours / capacity) - buffer)
        .clip(lower=0)
        .where(s.stage.eq("Dispatch") & s.actual_finish.isna())
    )
    s["scenario_finish"] = s.planned_finish + pd.to_timedelta(s.scenario_days, unit="D")
    return s


def overdue(capas, as_of):
    return (pd.to_datetime(capas.due_date) < pd.Timestamp(as_of)) & capas.status.ne(
        "Effective"
    )


def workbook(tables):
    stream = BytesIO()
    with pd.ExcelWriter(
        stream,
        engine="xlsxwriter",
        engine_kwargs={"options": {"strings_to_formulas": False, "strings_to_urls": False}},
    ) as writer:
        header = writer.book.add_format(
            {"bold": True, "bg_color": "#132B47", "font_color": "white"}
        )
        for name, df in tables.items():
            df.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.write_row(0, 0, df.columns.tolist(), header)
            sheet.freeze_panes(1, 1)
            sheet.autofilter(0, 0, len(df), len(df.columns) - 1)
            sheet.set_column(0, len(df.columns) - 1, 23)
    return stream.getvalue()
