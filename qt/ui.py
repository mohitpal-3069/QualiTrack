from html import escape

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from qt.analytics import capability, control, pareto, schedule, summary

BLUE = "#245eea"
TEAL = "#009987"
RED = "#d94c4c"
AMBER = "#df841d"
NAVY = "#183554"
PALETTE = [BLUE, TEAL, AMBER, "#7656ca", RED, NAVY]


def style():
    st.html("""<style>
    .stApp header {background:transparent;height:2.4rem}
    .stMainBlockContainer {padding:2.6rem 3.2vw 3rem;max-width:1700px}
    [data-testid=stSidebar] {min-width:270px;max-width:270px}
    [data-testid=stSidebarUserContent]{padding:0 .2rem}
    [data-testid=stSidebarNav] {padding-top:0}
    [data-testid=stSidebarNavLink] {padding:.6rem .8rem;margin:.13rem .4rem}
    [data-testid=stSidebarNavLink][aria-current=page]{background:#235fe2}
    [data-testid=stSidebarNavLink][aria-current=page] * {color:white}
    [data-testid=stSidebarHeader]{height:4.7rem;padding:1rem .75rem;margin-bottom:5px}
    [data-testid=stSidebarHeader] img {height:38px!important;max-width:165px!important;width:165px}
    [data-testid=stSidebar] input {font-size:14px}
    .stMain [data-testid=stVerticalBlock][overflow=visible] {background:white;border-radius:12px}
    .stMain [data-testid=stVerticalBlockBorderWrapper],.stMain [data-testid=stVerticalBlock][style*="border:"] {background:white}
    .stMain [data-testid=stLayoutWrapper] > [data-testid=stVerticalBlockBorderWrapper] {background:white}
    .stMain h1 {margin:.35rem 0;font-size:clamp(26px,2.3vw,38px);letter-spacing:-1.25px;padding:0 0 .3rem}
    .stMain h3 {font-size:18px;letter-spacing:-.4px;padding:.15rem 0}
    .eyebrow{color:#346ad0;font-weight:700;font-size:11px;letter-spacing:1.8px}
    .tile {background:white;padding:16px 17px;border-radius:13px;border:1px solid #dfe6ef;box-shadow:0 3px 6px #18345404}
    .tile b{display:block;font-size:clamp(22px,2vw,34px);letter-spacing:-1px;line-height:1.6}
    .tile small,.muted{font-size:13px;color:#60738c}
    .tile .label{font-weight:600;font-size:14px;color:#485e79}
    .dot {display:inline-block;width:8px;height:8px;border-radius:3px;margin-right:8px}
    .note{padding:14px 18px;border-left:4px solid #2462ec;border-radius:5px 10px 10px 5px;background:#e7efff;font-size:15px;color:#163a73}
    .pill{background:#e3efff;color:#235abd;float:right;border-radius:20px;padding:6px 13px;font-size:12px;font-weight:600}
    @media(max-width:800px){.stMainBlockContainer{padding:3.6rem 1rem}.pill{float:none;display:inline-block;margin-bottom:8px}}
    </style>""")


def heading(label, desc, scope="PLANT  01   /   STEEL SHAFTS"):
    st.html(
        f'<div><span class="pill">Synthetic data &nbsp; • &nbsp; Q1 2025</span><div class="eyebrow">{scope}</div><h1>{label}</h1><div class="muted">{desc}</div></div>'
    )


def cards(*items):
    for col, (label, value, note, color) in zip(st.columns(len(items)), items):
        col.html(
            f'<div class="tile"><div class="label"><i class="dot" style="background:{color}"></i>{label}</div><b>{value}</b><small>{note}</small></div>'
        )


def note(msg):
    st.html(f'<div class="note">{escape(msg)}</div>')


def plot(fig, height=290):
    fig.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=15, b=28),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial", size=12, color="#526782"),
        colorway=PALETTE,
        legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0),
        hoverlabel=dict(bgcolor=NAVY, font_color="white"),
    )
    fig.update_xaxes(title=None, automargin=True, showgrid=False, zeroline=False)
    fig.update_yaxes(title=None, automargin=True, gridcolor="#e8eef6", zeroline=False)
    st.plotly_chart(
        fig,
        theme=None,
        width="stretch",
        config={"displaylogo": False, "responsive": True},
    )


def insight(d):
    a = pareto(d)
    if a.empty:
        return (
            "No failed units in this selection. Expand the sample before drawing conclusions."
        )
    top = a.iloc[0]
    m = summary(d, "machine").sort_values("copq").iloc[-1]
    return f"Leading defect category — {top.defect} ({top.units:,} units, {top.share:.0%} of failures). Prioritise {m.machine} for cost review (₹{m.copq:,.0f}). Check volume and product mix before attributing cause."


def overview(d, s):
    cards(
        ("Inspected", f"{len(d):,}", f"{d.day.nunique()} production days", BLUE),
        (
            "First-pass yield",
            f"{1 - d.failed.mean():.2%}",
            f"{(~d.failed).sum():,} accepted",
            TEAL,
        ),
        (
            "Defect rate",
            f"{d.failed.mean():.2%}",
            f"{d.failed.sum():,} failed units",
            RED,
        ),
        (
            "Scrap / rework",
            f"{d.scrap.sum():,} / {d.rework.sum():,}",
            "Units by disposition",
            AMBER,
        ),
        (
            "Poor quality cost",
            f"₹{d.copq.sum():,}",
            f"₹{d.copq.mean():.2f} per shaft",
            "#7952d1",
        ),
    )
    a = summary(d, "day").set_index("day")
    roll = a.rolling("7D").sum()
    left, right = st.columns([1.7, 1])
    with left.container(border=True):
        st.subheader("Defect rate trend")
        st.caption("Trailing 7 calendar days · weighted by inspection volume")
        f = go.Figure()
        f.add_scatter(
            x=a.index,
            y=a.rate,
            name="Daily",
            mode="lines+markers",
            marker_size=4,
            line=dict(color="#b6cefa", width=1.4),
        )
        f.add_scatter(
            x=a.index,
            y=roll.failures / roll.units,
            name="7-day rate",
            line=dict(color=BLUE, width=3),
            fill="tozeroy",
            fillcolor="rgba(43,103,237,.08)",
        )
        f.update_layout(
            hovermode="x unified", yaxis=dict(tickformat=".0%", rangemode="tozero")
        )
        if len(a) > 1:
            f.update_xaxes(range=[a.index.min(), a.index.max()], tickformat="%d %b")
        plot(f, 260)
    with right.container(border=True):
        st.subheader("Defect mix")
        st.caption("Failed units by primary defect")
        p = pareto(d).iloc[::-1]
        if p.empty:
            st.info("All units passed.")
        else:
            f = go.Figure(
                go.Bar(
                    x=p.units,
                    y=p.defect,
                    orientation="h",
                    text=p.units,
                    textposition="outside",
                    marker_color=["#9abaf9"] * (len(p) - 1) + [BLUE],
                    width=0.57,
                )
            )
            f.update_xaxes(range=[0, p.units.max() * 1.22], visible=False)
            f.update_yaxes(showgrid=False)
            plot(f, 260)
    note(insight(d))
    left, right = st.columns([1.7, 1])
    with left.container(border=True):
        st.subheader("Machine performance")
        table(summary(d, "machine"))
    with right.container(border=True):
        st.subheader("Delivery watch")
        st.caption("Plant-wide · 31 Mar · hypothetical exposure")
        for row in s[s.scenario_days.notna()].itertuples():
            st.markdown(
                f"**PO {row.order_id}** &nbsp; · &nbsp; Due {row.planned_finish:%d %b} &nbsp; · &nbsp; **+{row.scenario_days:.0f} days**"
            )
        st.caption("Assumes 8 recovery hours/day and 1 day of float. See Project controls.")


def table(a):
    display = a.copy()
    for name in ["rate", "fpy", "low", "high"]:
        display[name] = display[name] * 100
    st.dataframe(
        display,
        column_config={
            k: st.column_config.NumberColumn(
                ("FPY" if k == "fpy" else k.title()), format="%.2f%%"
            )
            for k in ["rate", "fpy", "low", "high"]
        }
        | {"copq": st.column_config.NumberColumn("COPQ", format="₹%d")},
        hide_index=True,
        width="stretch",
    )


def explore(d):
    dim = st.radio(
        "Compare by",
        ["supplier", "machine", "shift_name", "operator_code", "order_id"],
        horizontal=True,
        format_func=lambda x: x.replace("_", " ").title(),
    )
    a = summary(d, dim).sort_values("rate")
    a[dim] = a[dim].astype(str)
    with st.container(border=True):
        st.subheader("Defect rate by " + dim.replace("_", " "))
        f = go.Figure(
            go.Bar(
                x=a[dim],
                y=a.rate,
                error_y=dict(array=a.high - a.rate, arrayminus=a.rate - a.low, color=NAVY),
                marker_color=TEAL,
            )
        )
        f.update_yaxes(tickformat=".1%")
        f.update_xaxes(type="category")
        plot(f)
        st.caption(
            "Low and high show 95% Wilson intervals assuming independent units. Small samples and clustered failures limit comparisons."
        )
        table(a)
    left, right = st.columns(2)
    with left.container(border=True):
        st.subheader("Dimensional distribution")
        measure = st.selectbox("Measurement in mm", ["diameter", "shaft_length"])
        f = px.histogram(d, x=measure, nbins=48)
        for v in (24.95, 25.05) if measure == "diameter" else (149.8, 150.2):
            f.add_vline(x=v, line_dash="dot", line_color=RED)
        plot(f)
        st.caption("Red lines mark specification limits.")
    with right.container(border=True):
        st.subheader("Descriptive statistics · mm")
        st.dataframe(d[["diameter", "shaft_length"]].describe(), width="stretch")
    st.dataframe(d, hide_index=True)


def spc(all_data):
    machine = st.selectbox("Process stream", sorted(all_data.machine.unique()), index=2)
    d = all_data[all_data.machine == machine]
    charts = control(d)
    baseline = d[d.day < pd.Timestamp("2025-01-31")]
    phase = st.radio(
        "Capability window", ["Baseline", "Monitoring", "Full quarter"], horizontal=True
    )
    window = {
        "Baseline": baseline,
        "Monitoring": d.loc[~d.index.isin(baseline.index)],
        "Full quarter": d,
    }[phase]
    caps = capability(window)
    cards(
        *[
            (
                k,
                f"{v:.3f}",
                "Within subgroup" if k.startswith("C") else "Overall variation",
                BLUE if k.startswith("C") else TEAL,
            )
            for k, v in caps.items()
        ]
    )
    st.caption(
        "Diameter 25.00 ± 0.05 mm · subgroup size 5 · estimates assume a stable, approximately normal process. Treat as descriptive pending stability and measurement checks."
    )
    if any(t[t.phase == "Baseline"].signal.any() for t in charts.values()):
        st.warning(
            "Baseline signals detected. Investigate before accepting these provisional limits. No points removed."
        )
    for key, title in [
        ("spread", "R · diameter range (mm)"),
        ("mean", "X-bar · mean diameter (mm)"),
        ("rate", "p · daily fraction defective"),
    ]:
        t = charts[key]
        with st.container(border=True):
            st.subheader(title)
            st.caption(
                f"{int(t[t.phase == 'Monitor'].signal.sum())} monitoring signals outside 3σ limits · shaded baseline 01–30 Jan"
            )
            x = t.day if key == "rate" else t.sampled_at
            f = go.Figure()
            f.add_vrect(
                x0="2025-01-01",
                x1="2025-01-31",
                fillcolor=BLUE,
                opacity=0.06,
                line_width=0,
            )
            for col, color in [("lower", AMBER), ("center", TEAL), ("upper", AMBER)]:
                f.add_scatter(
                    x=x,
                    y=t[col],
                    name=col.title(),
                    mode="lines",
                    line=dict(color=color, width=1.6, dash="dash"),
                )
            if key == "rate":
                st.caption(
                    "Small daily samples make normal limits approximate. Compare the dotted equal-tail binomial bounds before investigating."
                )
                for side in ["upper", "lower"]:
                    f.add_scatter(
                        x=x,
                        y=t["exact_" + side],
                        name="Exact " + side,
                        mode="lines",
                        line=dict(color=NAVY, dash="dot"),
                    )
                f.update_yaxes(tickformat=".0%")
            f.add_scatter(
                x=x,
                y=t.value,
                name="Observed",
                mode="lines",
                line=dict(color=BLUE, width=1.3),
            )
            f.add_scatter(
                x=x[t.signal],
                y=t.value[t.signal],
                mode="markers",
                marker=dict(size=7, color=RED),
                name="Signal",
            )
            plot(f, 280)
            with st.expander("Review observations"):
                st.dataframe(t, hide_index=True)


def costs(d):
    total = d.copq.sum()
    cards(
        *[
            (
                label,
                f"₹{d[c].sum():,}",
                f"{d[c].sum() / max(1, total):.1%} of COPQ",
                color,
            )
            for c, label, color in [
                ("material", "Scrap material", BLUE),
                ("labour", "Rework labour", TEAL),
                ("retest", "Retesting", AMBER),
            ]
        ]
    )
    left, right = st.columns([1.5, 1])
    with left.container(border=True):
        st.subheader("Internal failure cost · INR")
        a = d[d.failed].groupby("defect")[["material", "labour", "retest"]].sum()
        if a.empty:
            st.info("No failure costs in this selection.")
        else:
            plot(px.bar(a, x=a.index, y=list(a.columns), color_discrete_sequence=PALETTE))
    with right.container(border=True):
        st.subheader("Savings scenario")
        targets = st.multiselect(
            "Target defects",
            sorted(d.loc[d.failed, "defect"].unique()),
            default=pareto(d).defect.head(1).tolist(),
        )
        reduction = st.slider("Assumed reduction (%)", 0, 100, 25)
        spend = st.number_input("Intervention cost (₹)", 0, 10000000, 5000)
        gross = d.loc[d.defect.isin(targets), "copq"].sum() * reduction / 100
        st.metric("Hypothetical net benefit", f"₹{gross - spend:,.0f}")
        st.caption(
            f"₹{gross:,.0f} avoided cost less intervention. Same volume and unit cost over the selected period. No realised savings."
        )
    table(summary(d, "supplier"))


def projects(raw, risk):
    left, right = st.columns(2)
    capacity = left.slider("Recovery capacity · hours / calendar day", 1, 24, 8)
    buffer = right.slider("Assumed float · days", 0, 7, 1)
    s = schedule(raw, capacity, buffer)
    closed = s.dropna(subset=["actual_finish"])
    cards(
        ("Gates complete", f"{len(closed)} / {len(s)}", "At 31 March", TEAL),
        (
            "Late completions",
            str((closed.variance_days > 0).sum()),
            "Positive variance",
            AMBER,
        ),
        ("Open late", str((s.open_late_days > 0).sum()), "Past planned finish", RED),
        (
            "Dispatch exposure",
            f"{(s.scenario_days > 0).sum()} orders",
            "Hypothetical",
            BLUE,
        ),
    )
    with st.container(border=True):
        st.subheader("Production order milestones")
        orders = sorted(s.order_id.unique(), reverse=True)
        selected = st.multiselect("Orders on timeline", orders, default=orders[:5])
        a = s[s.order_id.isin(selected)].copy()
        if not a.empty:
            a["gate"] = "PO " + a.order_id.astype(str) + "  ·  " + a.stage
            a["end"] = a.planned_finish + pd.Timedelta(days=1)
            f = px.timeline(
                a,
                x_start="planned_start",
                x_end="end",
                y="gate",
                color="stage",
                color_discrete_sequence=[BLUE, TEAL],
                hover_data=["planned_finish"],
            )
            for col, title, color in [
                ("actual_finish", "Actual", NAVY),
                ("scenario_finish", "Scenario", RED),
            ]:
                b = a.dropna(subset=[col])
                f.add_scatter(
                    x=b[col],
                    y=b.gate,
                    mode="markers",
                    marker=dict(
                        color=color,
                        size=11,
                        symbol="diamond",
                        line=dict(color="white", width=1),
                    ),
                    name=title,
                )
            f.update_yaxes(categoryorder="array", categoryarray=a.gate.tolist()[::-1])
            plot(f, max(320, 32 * len(a) + 80))
        st.caption(
            "Bars include the planned finish day. Variance = actual minus planned finish in calendar days. Positive means late."
        )
        st.dataframe(s, hide_index=True)
    note(
        "Stress test for open dispatches only. Assume all order failures still require recovery (2 h per scrap and 0.5 h per rework). Round up to days and subtract float, floored at zero. No critical path or dependency model."
    )
    risk = risk.copy()
    risk["score"] = risk.likelihood * risk.impact
    with st.container(border=True):
        st.subheader("Probability × impact")
        st.caption(
            "Ordinal ratings 1–5 · horizontal impact, vertical likelihood · labels identify open risks. Scores of 15+ trigger escalation."
        )
        f = go.Figure(
            go.Heatmap(
                x=list(range(1, 6)),
                y=list(range(1, 6)),
                z=[[i * j for j in range(1, 6)] for i in range(1, 6)],
                colorscale=[
                    [0, "#d4f3ea"],
                    [0.35, "#fce9bc"],
                    [0.58, "#ffb8ab"],
                    [1, "#ed7979"],
                ],
                xgap=4,
                ygap=4,
                showscale=False,
                hovertemplate="Impact %{x} · Likelihood %{y} · Score %{z}<extra></extra>",
            )
        )
        for (x, y), group in risk.groupby(["impact", "likelihood"]):
            f.add_annotation(
                x=x,
                y=y,
                text=", ".join("R" + str(i) for i in group.risk_id),
                showarrow=False,
                font_color=NAVY,
            )
        f.update_xaxes(dtick=1)
        f.update_yaxes(dtick=1)
        plot(f)
        st.dataframe(
            risk.sort_values("score", ascending=False), hide_index=True, width="stretch"
        )
