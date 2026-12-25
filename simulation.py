"""QualiTrack Streamlit entry point."""

import pandas as pd
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from qt import analytics as an
from qt import db, ui, workflow

st.set_page_config(page_title="QualiTrack", page_icon=":material/verified:", layout="wide")
st.logo("logo.svg", size="large", icon_image="mark.svg")
ui.style()
PAGES = [
    ("Executive overview", "dashboard", "overview"),
    ("Performance", "monitoring", "performance"),
    ("Process control", "analytics", "control"),
    ("Root cause", "account_tree", "causes"),
    ("Cost analysis", "payments", "cost"),
    ("Project controls", "calendar_month", "projects"),
    ("CAPA register", "task_alt", "actions"),
    ("Reports", "download", "reports"),
]


@st.cache_resource
def engine():
    return db.connect()


@st.cache_data(ttl=300)
def snapshot():
    raw = db.facts(engine())
    data = an.clean(raw)
    if len(data) != 10000 or data.day.nunique() != 90:
        raise ValueError("Expected the complete 90-day demonstration dataset.")
    return (
        data,
        db.read(engine(), db.sql("exposure")),
        db.read(engine(), "SELECT * FROM risk JOIN milestone USING(milestone_id)"),
    )


def filters(d):
    with st.sidebar:
        st.divider()
        st.markdown("**Inspection filters**")
        dates = st.date_input(
            "Production dates",
            (d.day.min(), d.day.max()),
            min_value=d.day.min(),
            max_value=d.day.max(),
            format="DD/MM/YYYY",
            key="fdate",
        )
        if len(dates) != 2:
            st.info("Choose the end date.")
            st.stop()
        mask = d.day.between(*map(pd.Timestamp, dates))
        for col, label in [
            ("machine", "Machine"),
            ("supplier", "Supplier"),
            ("shift_name", "Shift"),
        ]:
            v = st.selectbox(label, ["All", *sorted(d[col].unique())], key="filter" + col)
            if v != "All":
                mask &= d[col].eq(v)
        if st.button("Reset filters", width="stretch"):
            for k in list(st.session_state):
                if k.startswith("filter") or k == "fdate":
                    del st.session_state[k]
            st.rerun()
    if not mask.any():
        st.info("No matching units. Change the inspection filters.")
        st.stop()
    return d[mask]


def report(d, s, risk, cases, actions):
    ui.note(ui.insight(d))
    st.markdown("### Inspection extract")
    st.caption(
        "CSV contains the selected inspections. Excel adds performance, plant-wide milestones, risks, evidence and actions."
    )
    st.download_button(
        "Download CSV",
        d.to_csv(index=False).encode("utf-8-sig"),
        "synthetic_inspections.csv",
        "text/csv",
    )
    if st.button("Prepare Excel workbook", type="primary"):
        tables = {
            "Read me": pd.DataFrame(
                {
                    "Synthetic Q1 2025": [
                        ui.insight(d),
                        "Inspection data filtered. Other registers are plant-wide.",
                        "Costs in INR. Rates stored as fractions. Dimensions in mm.",
                        "Order cost repeats by gate. Do not sum across milestones.",
                        "Scenario only. 8 h/day, 1 day float, 2 h/scrap, 0.5 h/rework.",
                    ]
                }
            ),
            "Inspections": d,
            "By machine": an.summary(d, "machine"),
            "By supplier": an.summary(d, "supplier"),
            "By shift": an.summary(d, "shift_name"),
            "Milestones": s,
            "Risks": risk,
            "CAPA": actions,
            "Investigations": cases,
        }
        st.download_button(
            "Download Excel",
            an.workbook(tables),
            "QualiTrack.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            on_click="ignore",
        )
    st.dataframe(d.head(100), hide_index=True)


def render(name, path):
    e = engine()
    data, raw, risk = snapshot()
    filtered = path in ["overview", "performance", "cost", "reports", "causes"]
    d = filters(data) if filtered else data
    if filtered:
        desc = f"{d.day.min():%d %b} – {d.day.max():%d %b %Y} &nbsp; / &nbsp; {len(d):,} inspections &nbsp; / &nbsp; {d.order_id.nunique()} production orders"
    else:
        desc = {
            "control": "Machine-specific limits frozen from the first 30 days · full quarter",
            "projects": "Plant-wide schedule and risk register · status at 31 March 2025",
            "actions": "Plant-wide corrective and preventive actions · live register",
        }[path]
    ui.heading(name, desc)
    if st.session_state.pop("flash", None):
        st.toast("Register updated")
    if path in ["causes", "actions", "reports"]:
        cases = db.read(e, "SELECT * FROM investigation ORDER BY case_id")
        actions = db.read(e, "SELECT * FROM capa ORDER BY due_date")
    if path == "overview":
        ui.overview(d, an.schedule(raw))
    elif path == "performance":
        ui.explore(d)
    elif path == "control":
        ui.spc(data)
    elif path == "causes":
        workflow.investigate(e, d, cases)
    elif path == "cost":
        ui.costs(d)
    elif path == "projects":
        ui.projects(raw, risk)
    elif path == "actions":
        workflow.actions(e, cases, actions)
    elif path == "reports":
        report(d, an.schedule(raw), risk, cases, actions)


def page(name, icon, path):
    def run():
        try:
            render(name, path)
        except SQLAlchemyError:
            st.error(
                "Database operation failed. Check MySQL connectivity, grants, linked records and schema initialization. Refresh before retrying."
            )
        except ValueError as exc:
            st.error(str(exc))

    return st.Page(
        run,
        title=name,
        icon=f":material/{icon}:",
        url_path=path,
        default=path == "overview",
    )


st.navigation([page(*p) for p in PAGES]).run()
