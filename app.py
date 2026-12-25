"""Real-data edition. Run simulation.py separately for the synthetic case."""

import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from qt import db, ui
from qt.analytics import workbook
from qt.steel import load, mix, sql_snapshot

st.set_page_config(page_title="QualiTrack · Steel faults", layout="wide")
st.logo("logo.svg", icon_image="mark.svg", size="large")
ui.style()


@st.cache_resource
def engine():
    return db.connect()


try:
    data = sql_snapshot(engine()) if os.getenv("STEEL_STORAGE") == "mysql" else load()
except SQLAlchemyError:
    st.error("Cannot read the UCI table. Check MySQL credentials, grants and import status.")
    st.stop()
except (OSError, ValueError) as exc:
    st.error(str(exc))
    st.stop()
with st.sidebar:
    st.subheader("Inspection scope")
    grades = st.multiselect("Steel type", ["A300", "A400"], default=["A300", "A400"])
    bounds = st.select_slider(
        "Plate thickness · source values",
        sorted(data.Steel_Plate_Thickness.unique().tolist()),
        value=(int(data.Steel_Plate_Thickness.min()), int(data.Steel_Plate_Thickness.max())),
    )
    st.divider()
    st.markdown("**UCI · Dataset 198**")
    st.markdown("[Steel Plates Faults](https://doi.org/10.24432/C5J88N)")
    st.caption("M. Buscema, S. Terzi & W. Tastle · CC BY 4.0")
    st.caption(
        "This view uses published fault observations only. The synthetic shaft simulation runs separately."
    )
d = data[data.grade.isin(grades) & data.Steel_Plate_Thickness.between(*bounds)]
st.html(
    '<div><span class="pill">Public data · UCI 198</span><div class="eyebrow">QUALITRACK / STEEL PLATES</div><h1>Fault analysis</h1><div class="muted">Each record describes a fault. Passing plates and production totals are unavailable.</div></div>'
)
if d.empty:
    st.info("Select a steel type or widen the thickness range.")
    st.stop()
a = mix(d)
top = a.iloc[0]
ui.cards(
    ("Fault records", f"{len(d):,}", "Of 1,941 published rows", ui.BLUE),
    ("Fault classes", len(a), "In this selection", ui.TEAL),
    ("Largest class", top.fault, f"{top.share:.1%} of records", ui.AMBER),
    ("Median area", f"{d.Pixels_Areas.median():,.1f}", "Pixels per fault", ui.BLUE),
)
lcol, rcol = st.columns([1.4, 1])
with lcol.container(border=True):
    st.subheader("Pareto · recorded faults")
    f = go.Figure(
        go.Bar(x=a.fault, y=a.records, name="Records", marker_color=ui.BLUE, text=a.records)
    )
    f.add_scatter(
        x=a.fault, y=a.cumulative, name="Cumulative share", yaxis="y2", line_color=ui.TEAL
    )
    f.update_layout(
        yaxis2=dict(
            overlaying="y",
            side="right",
            tickformat=".0%",
            range=[0, 1.06],
            showgrid=False,
            automargin=True,
        )
    )
    ui.plot(f, 310)
with rcol.container(border=True):
    st.subheader("Fault mix within each steel type")
    b = d.groupby(["grade", "fault"]).size().rename("count").reset_index()
    b["fraction"] = b["count"] / b.groupby("grade")["count"].transform("sum")
    f = px.bar(
        b,
        x="grade",
        y="fraction",
        color="fault",
        hover_data=["count"],
        color_discrete_sequence=ui.PALETTE + ["#8690ac"],
    )
    f.update_yaxes(tickformat=".0%")
    f.update_layout(legend_title_text="")
    ui.plot(f, 310)
ui.note(
    f"{top.fault} accounts for {top.records:,} of {len(d):,} selected records. "
    + (
        "Review the catch-all class before prioritising corrective actions."
        if top.fault == "Other Faults"
        else "Trace sample images and production lots before assigning a cause."
    )
    + " These shares cannot establish defect rates or supplier performance."
)
with st.container(border=True):
    st.subheader("Measurement comparison")
    metric = st.selectbox("Feature", list(data.columns[3:]))
    ui.plot(
        px.box(
            d,
            x="fault",
            y=metric,
            color="grade",
            hover_data=["source_row"],
            color_discrete_sequence=[ui.BLUE, ui.TEAL],
        ),
        340,
    )
    st.caption(
        "Values use source units. Boxes show the middle 50% of observations. Outliers are retained."
    )
st.subheader("Source records")
st.dataframe(d, hide_index=True, width="stretch")
left, right = st.columns(2)
left.download_button(
    "Download CSV", d.to_csv(index=False).encode(), "steel_faults.csv", "text/csv"
)
credit = pd.DataFrame(
    {
        "Attribution": [
            "Steel Plates Faults · M Buscema, S Terzi, W Tastle",
            "https://doi.org/10.24432/C5J88N",
            "CC BY 4.0 · https://creativecommons.org/licenses/by/4.0/",
            "Filtered rows, decoded labels, K_Scatch corrected. No production denominator.",
        ]
    }
)
right.download_button(
    "Download Excel",
    workbook({"Attribution": credit, "Faults": d, "Pareto": a, "Steel types": b}),
    "steel_faults.xlsx",
)
