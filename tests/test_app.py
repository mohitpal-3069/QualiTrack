"""Exercise the actual Streamlit widgets against an isolated test database."""

import os

import pytest
from streamlit.testing.v1 import AppTest

from qt import db

pytestmark = pytest.mark.skipif(
    os.getenv("DB_NAME") != "qualitrack_test", reason="Isolated MySQL required"
)


def test_app():
    e = db.connect()
    db.initialize(e)
    app = AppTest.from_file("simulation.py", default_timeout=35).run()
    assert not app.exception and not app.error
    app.selectbox[0].select("CNC-03").run()
    assert not app.exception and not app.error
    assert "2,500" in app.get("html")[1].proto.body
    app.button[0].click().run()
    assert "10,000" in app.get("html")[1].proto.body


def test_action_form():
    e = db.connect()
    db.initialize(e)
    script = """import streamlit as st
from qt import db, workflow
e=db.connect()
workflow.actions(e,db.read(e,'SELECT * FROM investigation'),db.read(e,'SELECT * FROM capa'))
"""
    app = AppTest.from_string(script, default_timeout=30).run()
    app.text_input[0].input("Inspect fixture")
    app.text_input[1].input("QA test")
    app.button[0].click().run()
    assert not app.error and not app.exception
    key = int(
        db.read(e, "SELECT MAX(action_id) AS id FROM capa WHERE owner='QA test'").id.item()
    )
    app.selectbox[0].select(key).run()
    app.text_input[1].input("Supervisor")
    app.button[0].click().run()
    assert (
        db.read(e, "SELECT owner FROM capa WHERE action_id=:id", id=key).owner.item()
        == "Supervisor"
    )
    app.checkbox[0].check().run()
    app.button[-1].click().run()
    assert db.read(e, "SELECT owner FROM capa WHERE action_id=:id", id=key).empty
