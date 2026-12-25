from streamlit.testing.v1 import AppTest

from qt.steel import load, mix


def test_source():
    d = load()
    assert len(d) == 1941 and d.source_row.is_unique
    assert d.grade.value_counts().to_dict() == {"A300": 777, "A400": 1164}
    assert mix(d).records.tolist() == [673, 402, 391, 190, 158, 72, 55]
    assert d.Pixels_Areas.median() == 174
    assert not d.drop(columns="source_row").duplicated().any()


def test_real_filters():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    assert not app.exception
    app.multiselect[0].set_value(["A300"]).run()
    assert len(app.dataframe[0].value) == 777
    app.multiselect[0].set_value([]).run()
    assert app.info and not app.exception
