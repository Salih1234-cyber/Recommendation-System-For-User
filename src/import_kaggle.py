import time
from pathlib import Path
import pandas as pd
from src.db import db_cursor


EVENT_WEIGHTS = {
    "view": 1.0,
    "cart": 3.0,
    "purchase": 5.0,
}


def import_csv_to_interactions(
    csv_path: str = "data/interactions.csv",
    user_col: str = "user_id",
    product_col: str = "product_id",
    event_col: str = "event_type",
) -> None:
    """CSV dosyasini okuyup temizler ve PostgreSQL'deki interactions tablosuna aktarir."""
    path = Path(csv_path)
    if not path.exists():
        print(f"CSV dosyasi bulunamadi: {csv_path}")
        return

    start_time = time.perf_counter()

    df = pd.read_csv(path)
    df = df.dropna(subset=[user_col, product_col, event_col]).copy()

    df["user_id"] = df[user_col].astype(int)
    df["product_id"] = df[product_col].astype(int)
    df["event_type"] = df[event_col].astype(str).str.strip().str.lower()
    df = df[df["event_type"].isin(EVENT_WEIGHTS.keys())]
    df["weight"] = df["event_type"].map(EVENT_WEIGHTS)

    records = list(
        df[["user_id", "product_id", "event_type", "weight"]].itertuples(index=False, name=None)
    )

    with db_cursor() as cur:
        cur.executemany(
            """
            INSERT INTO interactions (user_id, product_id, event_type, weight)
            VALUES (%s, %s, %s, %s);
            """,
            records,
        )

    elapsed = time.perf_counter() - start_time
    print(f"{len(records)} kayit {elapsed:.3f} saniyede PostgreSQL'e aktarildi.")


if __name__ == "__main__":
    import_csv_to_interactions("data/interactions.csv")