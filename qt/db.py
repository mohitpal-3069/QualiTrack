"""MySQL access. All variable values are bound parameters."""

import json
import os
from datetime import date

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

from qt.generate import CATEGORIES, DEFECTS, ROOT, generate


def connect():
    load_dotenv(ROOT / ".env")
    if not os.getenv("DB_PASSWORD"):
        raise ValueError("Set DB_PASSWORD in .env or the environment.")
    args = {"connect_timeout": 6}
    if os.getenv("DB_SOCKET"):
        args["unix_socket"] = os.environ["DB_SOCKET"]
    if os.getenv("DB_CA"):
        args.update(ssl_ca=os.environ["DB_CA"], ssl_verify_cert=True, ssl_verify_identity=True)
    url = URL.create(
        "mysql+pymysql",
        username=os.getenv("DB_USER", "qt_app"),
        password=os.environ["DB_PASSWORD"],
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "qualitrack"),
    )
    return create_engine(url, connect_args=args, pool_pre_ping=True, hide_parameters=True)


def sql(name):
    return (ROOT / "sql" / f"{name}.sql").read_text()


def read(engine, query, **params):
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn, params=params)


def facts(engine):
    return read(engine, sql("facts"), start="2025-01-01", stop="2025-04-01")


def initialize(engine):
    with engine.begin() as conn:
        for cmd in sql("schema").split(";"):
            if cmd.strip():
                conn.execute(text(cmd))
        if conn.scalar(text("SELECT COUNT(*) FROM inspection")):
            print("Existing snapshot retained")
            return
        for name, df in generate().items():
            df.to_sql(
                name,
                conn,
                if_exists="append",
                index=False,
                chunksize=500,
                method="multi",
            )


def add_case(engine, defect, category, hypothesis, whys, evidence, assessment):
    if (
        defect not in DEFECTS
        or category not in CATEGORIES
        or assessment not in ["Untested", "Supported", "Contradicted", "Inconclusive"]
    ):
        raise ValueError("Invalid investigation classification")
    if len(whys) != 5 or not all(x.strip() for x in [hypothesis, evidence, *whys]):
        raise ValueError("Supply a hypothesis, five answers and an evidence note.")
    with engine.begin() as conn:
        conn.execute(
            text("""INSERT INTO investigation(defect,category,hypothesis,whys,evidence,assessment)
        VALUES (:d,:c,:h,:w,:e,:a)"""),
            dict(
                d=defect,
                c=category,
                h=hypothesis,
                w=json.dumps(whys),
                e=evidence,
                a=assessment,
            ),
        )


STATES = ["Open", "In progress", "Pending review", "Effective", "Ineffective"]


def save(engine, values, action_id=None, revision=None):
    if values["status"] not in STATES or not all(
        values[k].strip() for k in ["owner", "action_text"]
    ):
        raise ValueError("Provide an action, owner and valid status.")
    if values["status"] in STATES[-2:]:
        if not (
            values["verification"].strip()
            and values["reviewer"].strip()
            and values["reviewed_on"]
            and values["reviewed_on"] <= date.today()
        ):
            raise ValueError("Record evidence, reviewer and a non-future review date.")
    else:
        values = dict(values, reviewed_on=None, reviewer="", verification="")
    query = """INSERT INTO capa (case_id,action_text,owner,due_date,status,verification,reviewer,reviewed_on)
        VALUES (:case_id,:action_text,:owner,:due_date,:status,:verification,:reviewer,:reviewed_on)"""
    if action_id is not None:
        query = """UPDATE capa SET case_id=:case_id,action_text=:action_text,owner=:owner,due_date=:due_date,
        status=:status, verification=:verification,reviewer=:reviewer,reviewed_on=:reviewed_on,
        revision=revision+1 WHERE action_id=:id AND revision=:v"""
    mutate(engine, query, dict(values, id=action_id, v=revision))


def mutate(engine, query, params):
    with engine.begin() as conn:
        if conn.execute(text(query), params).rowcount != 1:
            raise ValueError("Record changed in another session. Reload and retry.")


def delete(engine, action_id, revision):
    mutate(
        engine,
        "DELETE FROM capa WHERE action_id=:id AND revision=:v",
        dict(id=action_id, v=revision),
    )


if __name__ == "__main__":
    engine = connect()
    initialize(engine)
    print(len(facts(engine)), "inspections")
