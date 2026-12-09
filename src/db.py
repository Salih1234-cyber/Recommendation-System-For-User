from contextlib import contextmanager
import psycopg2
import pandas as pd
from src.config import DBConfig


def get_connection(config: DBConfig | None = None):
    cfg = config or DBConfig()
    return psycopg2.connect(
        host=cfg.host,
        port=cfg.port,
        dbname=cfg.dbname,
        user=cfg.user,
        password=cfg.password,
    )


@contextmanager
def db_cursor(config: DBConfig | None = None):
    conn = get_connection(config)
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def fetch_df(query: str, params: tuple | None = None, config: DBConfig | None = None) -> pd.DataFrame:
    conn = get_connection(config)
    try:
        return pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()