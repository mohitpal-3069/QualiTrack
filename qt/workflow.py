import json
from datetime import date
from html import escape

import plotly.graph_objects as go
import streamlit as st

from qt import db
from qt.analytics import overdue, pareto
from qt.generate import CATEGORIES, DEFECTS
from qt.ui import BLUE, NAVY, RED, TEAL, cards, plot


def investigate(engine, d, cases):
    p = pareto(d)
    with st.container(border=True):
        st.subheader("Pareto · primary defects")
        if p.empty:
            st.info("No failures in selection. Investigations remain available.")
        else:
            f = go.Figure(go.Bar(x=p.defect, y=p.units, name="Units", marker_color=BLUE))
            f.add_scatter(
                x=p.defect,
                y=p.share,
                yaxis="y2",
                name="Cumulative share",
                line_color=TEAL,
            )
            f.update_layout(
                yaxis2=dict(
                    overlaying="y",
                    side="right",
                    range=[0, 1.06],
                    tickformat=".0%",
                    showgrid=False,
                )
            )
            plot(f, 260)
    defect = st.selectbox("Investigate defect · all evidence", DEFECTS, index=2)
    subset = cases[cases.defect == defect]
    with st.container(border=True):
        st.subheader("Fishbone · 6M hypotheses")
        f = go.Figure()
        f.add_shape(type="line", x0=0, x1=9, y0=0, y1=0, line_color=NAVY)
        for i, cat in enumerate(CATEGORIES):
            x = 2 + 3 * (i % 3)
            sign = 1 if i < 3 else -1
            a = subset[subset.category == cat]
            hover = "<br>".join(escape(v) for v in a.hypothesis) or "No entries"
            f.add_scatter(
                x=[x, x - 1],
                y=[0, sign],
                mode="lines+markers",
                marker_color=BLUE if len(a) else "#97abc2",
                text=hover,
                hovertemplate="%{text}<extra></extra>",
                showlegend=False,
            )
            f.add_annotation(
                x=x - 1,
                y=1.28 * sign,
                text=f"{cat} ({len(a)})",
                showarrow=False,
                font_color=NAVY,
            )
        f.add_annotation(
            x=9,
            y=0,
            text=defect,
            xanchor="left",
            showarrow=False,
            bgcolor=NAVY,
            font_color="white",
            borderpad=8,
        )
        f.update_xaxes(visible=False, range=[-0.5, 12])
        f.update_yaxes(visible=False, range=[-1.6, 1.6])
        plot(f, 230)
        st.caption(
            "Hover over a branch to read hypotheses. Evidence assessments are user judgements. No cause has been independently verified."
        )
    for item in subset.itertuples():
        with st.expander(f"#{item.case_id} · {item.category} · {item.hypothesis}"):
            for n, answer in enumerate(json.loads(item.whys), 1):
                st.text(f"Why {n} — {answer}")
            st.text(item.assessment + " · " + item.evidence)
    with st.form("newcase" + defect, clear_on_submit=True):
        st.subheader("Log investigation")
        category = st.selectbox("6M branch", CATEGORIES)
        h = st.text_input("Hypothesis", max_chars=180)
        answers = [st.text_input(f"Why {i}", max_chars=300) for i in range(1, 6)]
        evidence = st.text_area(
            "Evidence reference, observation and limitations", max_chars=3000
        )
        result = st.selectbox(
            "Assessment", ["Untested", "Supported", "Contradicted", "Inconclusive"]
        )
        if st.form_submit_button("Save evidence", type="primary"):
            db.add_case(engine, defect, category, h, answers, evidence, result)
            st.rerun()


def actions(engine, cases, a):
    today = st.date_input("Check deadlines as of", date.today())
    a["overdue"] = overdue(a, today)
    cards(
        (
            "Outstanding",
            str(a.status.ne("Effective").sum()),
            "Includes failed checks",
            BLUE,
        ),
        ("Overdue", str(a.overdue.sum()), "Past due and unresolved", RED),
        ("Effective", str(a.status.eq("Effective").sum()), "Reviewer recorded", TEAL),
    )
    if a.overdue.any():
        st.warning("Follow up with " + ", ".join(a.loc[a.overdue, "owner"].unique()))
    st.dataframe(a.sort_values("overdue", ascending=False), hide_index=True, width="stretch")
    key = st.selectbox(
        "Create or manage action",
        [0, *a.action_id.tolist()],
        format_func=lambda i: f"Action #{i}" if i else "New action",
    )
    v = a[a.action_id == key].iloc[0].to_dict() if key else {}
    token = f"{key}-{v.get('revision', 0)}"
    links = {
        i.case_id: f"#{i.case_id} · {i.defect} · {i.hypothesis}" for i in cases.itertuples()
    }
    with st.form("action" + token, clear_on_submit=not key):
        case = st.selectbox(
            "Linked investigation",
            list(links),
            index=list(links).index(v.get("case_id", next(iter(links)))),
            format_func=links.get,
        )
        action = st.text_input(
            "Corrective or preventive action", v.get("action_text", ""), max_chars=200
        )
        left, right = st.columns(2)
        owner = left.text_input("Owner", v.get("owner", ""), max_chars=60)
        due = right.date_input("Due date", v.get("due_date", today))
        status = st.selectbox(
            "Status", db.STATES, index=db.STATES.index(v.get("status", "Open"))
        )
        st.caption(
            "For Effective or Ineffective, record a reviewer, review date and measured outcome. Other states clear verification fields."
        )
        reviewer = st.text_input("Reviewer", v.get("reviewer", ""), max_chars=60)
        reviewed = st.date_input("Review date", v.get("reviewed_on") or None)
        evidence = st.text_area(
            "Effectiveness evidence · target vs result",
            v.get("verification", ""),
            max_chars=3000,
        )
        if st.form_submit_button("Save action", type="primary"):
            db.save(
                engine,
                dict(
                    action_text=action,
                    owner=owner,
                    due_date=due,
                    status=status,
                    case_id=case,
                    verification=evidence,
                    reviewer=reviewer,
                    reviewed_on=reviewed,
                ),
                key or None,
                v.get("revision"),
            )
            st.session_state.flash = "Action saved"
            st.rerun()
    if key:
        consent = st.checkbox("Permanently delete this action", key="confirm" + token)
        if st.button("Delete action", disabled=not consent):
            db.delete(engine, key, v["revision"])
            st.session_state.flash = "Action deleted"
            st.rerun()
