import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from .config import DATABASE_URL, SQL_DIR


def get_engine(url: str = DATABASE_URL) -> Engine:
    return create_engine(url)


def run_sql_file(engine: Engine, name: str) -> None:
    with engine.begin() as conn:
        conn.exec_driver_sql((SQL_DIR / name).read_text(encoding="utf-8"))


def query(engine: Engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def load_raw(engine: Engine, raw: pd.DataFrame) -> None:
    raw.to_sql("tickets", engine, schema="raw", if_exists="append", index=False)


def load_staging(engine: Engine, branches, products, orders, tickets) -> None:
    for name, frame in [("branches", branches), ("products", products), ("orders", orders), ("tickets", tickets)]:
        frame.to_sql(name, engine, schema="staging", if_exists="append", index=False)
