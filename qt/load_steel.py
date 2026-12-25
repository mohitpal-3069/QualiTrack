"""One-time import into an empty MySQL table using a loader account."""

from sqlalchemy import text

from qt.db import connect
from qt.steel import load, sql_snapshot


def install(engine):
    data = load()
    with engine.begin() as conn:
        data.head(0).to_sql("uci_plate_fault", conn, index=False, if_exists="fail")
        conn.execute(
            text(
                "ALTER TABLE uci_plate_fault ADD PRIMARY KEY (source_row), ADD INDEX ix_grade (grade(4), Steel_Plate_Thickness)"
            )
        )
        data.to_sql("uci_plate_fault", conn, index=False, if_exists="append", chunksize=250)
    return sql_snapshot(engine)


if __name__ == "__main__":
    print(len(install(connect())), "UCI fault records verified")
