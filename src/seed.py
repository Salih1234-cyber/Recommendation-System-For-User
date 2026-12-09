from pathlib import Path
import pandas as pd
from src.db import db_cursor


EVENT_WEIGHTS = {
    "view": 1.0,
    "cart": 3.0,
    "purchase": 5.0,
}


def seed_sample_data() -> None:
    sample_users = [
        ("ayse_yilmaz", "18-24", "Istanbul"),
        ("kerem_kaya", "25-34", "Ankara"),
        ("zeynep_demir", "18-24", "Izmir"),
        ("mert_ozturk", "25-34", "Bursa"),
        ("elif_sahin", "35-44", "Istanbul"),
    ]

    sample_products = [
        ("Kablosuz Kulaklik", "Electronics", 1499.00),
        ("Mekanik Klavye", "Electronics", 2299.00),
        ("Kos Ayakkabisi", "Sports", 2850.00),
        ("Matara 1L", "Sports", 420.00),
        ("Kahve Demleme Seti", "Home", 1150.00),
        ("Masa Lambasi", "Home", 780.00),
        ("Sirt Cantasi", "Accessories", 1340.00),
        ("Akilli Bileklik", "Electronics", 1690.00),
    ]

    sample_interactions = [
        (1, 1, "purchase", 5.0),
        (1, 8, "view", 1.0),
        (1, 2, "cart", 3.0),
        (2, 2, "purchase", 5.0),
        (2, 1, "purchase", 5.0),
        (2, 6, "view", 1.0),
        (3, 3, "purchase", 5.0),
        (3, 4, "cart", 3.0),
        (3, 7, "view", 1.0),
        (4, 3, "view", 1.0),
        (4, 4, "purchase", 5.0),
        (4, 2, "view", 1.0),
        (5, 5, "purchase", 5.0),
        (5, 6, "cart", 3.0),
        (5, 1, "view", 1.0),
    ]

    with db_cursor() as cur:
        for username, age_group, city in sample_users:
            cur.execute(
                """
                INSERT INTO users (username, age_group, city)
                VALUES (%s, %s, %s)
                ON CONFLICT (username) DO NOTHING;
                """,
                (username, age_group, city),
            )

        cur.execute("SELECT COUNT(*) FROM products;")
        product_count = cur.fetchone()[0]
        if product_count == 0:
            cur.executemany(
                """
                INSERT INTO products (title, category, price)
                VALUES (%s, %s, %s);
                """,
                sample_products,
            )

        cur.execute("SELECT COUNT(*) FROM interactions;")
        interaction_count = cur.fetchone()[0]
        if interaction_count == 0:
            cur.executemany(
                """
                INSERT INTO interactions (user_id, product_id, event_type, weight)
                VALUES (%s, %s, %s, %s);
                """,
                sample_interactions,
            )


def seed_from_csv(csv_path: str) -> None:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV dosyasi bulunamadi: {csv_path}")

    df = pd.read_csv(path)
    required_cols = {"user_id", "product_id", "event_type"}
    if not required_cols.issubset(df.columns):
        raise ValueError(f"CSV dosyasinda su kolonlar olmali: {required_cols}")

    df = df.dropna(subset=["user_id", "product_id", "event_type"]).copy()
    df["user_id"] = df["user_id"].astype(int)
    df["product_id"] = df["product_id"].astype(int)
    df["event_type"] = df["event_type"].astype(str).str.strip().str.lower()
    df = df[df["event_type"].isin(EVENT_WEIGHTS.keys())]
    df["weight"] = df["event_type"].map(EVENT_WEIGHTS)

    rows = list(
        df[["user_id", "product_id", "event_type", "weight"]].itertuples(index=False, name=None)
    )

    with db_cursor() as cur:
        cur.executemany(
            """
            INSERT INTO interactions (user_id, product_id, event_type, weight)
            VALUES (%s, %s, %s, %s);
            """,
            rows,
        )


if __name__ == "__main__":
    seed_sample_data()
    print("Ornek veriler PostgreSQL veritabanina basariyla eklendi.")