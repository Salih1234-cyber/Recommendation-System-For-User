import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split
from src.db import db_cursor, fetch_df


MODEL_NAME = "item_cosine_v1"


def load_interactions() -> pd.DataFrame:
    """PostgreSQL'deki interactions tablosundan veriyi çeker."""
    query = """
        SELECT user_id, product_id, weight
        FROM interactions;
    """
    df = fetch_df(query)
    # Eksik veya geçersiz değer varsa temizleyelim
    df = df.dropna(subset=["user_id", "product_id", "weight"]).copy()
    df["user_id"] = df["user_id"].astype(int)
    df["product_id"] = df["product_id"].astype(int)
    df["weight"] = df["weight"].astype(float)
    return df


def build_similarity_matrix(interactions_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Kullanıcı-ürün matrisini ve ürün-ürün benzerlik matrisini oluşturur."""
    # Satırlar: user_id, Sütunlar: product_id, Değerler: weight
    user_item = interactions_df.pivot_table(
        index="user_id",
        columns="product_id",
        values="weight",
        aggfunc="sum",
        fill_value=0.0,
    )

    # Ürünleri satır yapıp (transpose) ürünler arası kosinüs benzerliğini hesaplarız
    item_similarity = cosine_similarity(user_item.T)
    sim_df = pd.DataFrame(
        item_similarity,
        index=user_item.columns,
        columns=user_item.columns,
    )
    return user_item, sim_df


def evaluate_model(interactions_df: pd.DataFrame, top_k: int = 2) -> float:
    """Etkileşimlerin bir kısmını test ayırıp basit bir Hit Rate@K skoru hesaplar."""
    if len(interactions_df) < 6:
        print("Uyari: Veri az oldugu icin degerlendirme skoru 0.0 olarak alindi.")
        return 0.0

    train_df, test_df = train_test_split(
        interactions_df,
        test_size=0.25,
        random_state=42,
    )

    user_item_train, sim_df = build_similarity_matrix(train_df)
    hits = 0
    total = 0

    for row in test_df.itertuples(index=False):
        user_id = int(row.user_id)
        actual_product_id = int(row.product_id)

        if user_id not in user_item_train.index:
            continue

        total += 1
        recommended_ids = [
            prod_id
            for prod_id, _ in generate_user_recommendations(
                user_id=user_id,
                user_item=user_item_train,
                sim_df=sim_df,
                top_k=top_k,
            )
        ]
        if actual_product_id in recommended_ids:
            hits += 1

    hit_rate = (hits / total) if total > 0 else 0.0
    print(f"Model Degerlendirme (Hit Rate@{top_k}): {hit_rate:.4f} ({hits}/{total})")
    return hit_rate


def generate_user_recommendations(
    user_id: int,
    user_item: pd.DataFrame,
    sim_df: pd.DataFrame,
    top_k: int = 3,
) -> list[tuple[int, float]]:
    """Belirli bir kullanıcı için en yüksek skorlu öneri listesini döndürür."""
    user_vector = user_item.loc[user_id]
    seen_products = set(user_vector[user_vector > 0].index)

    scores: dict[int, float] = {}

    for target_product in sim_df.columns:
        # Kullanıcının zaten etkileşime girdiği ürünleri tekrar önermeyelim
        if target_product in seen_products:
            continue

        score = 0.0
        for seen_product in seen_products:
            if seen_product in sim_df.index:
                similarity = float(sim_df.loc[seen_product, target_product])
                weight = float(user_vector[seen_product])
                score += similarity * weight

        if score > 0:
            scores[int(target_product)] = round(score, 5)

    # Skora göre büyükten küçüğe sıralayıp ilk top_k ürünü alalım
    sorted_recs = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return sorted_recs[:top_k]


def save_recommendations_to_db(user_id: int, recs: list[tuple[int, float]]) -> None:
    """Üretilen önerileri PostgreSQL'deki recommendations tablosuna yazar."""
    with db_cursor() as cur:
        for product_id, score in recs:
            cur.execute(
                """
                INSERT INTO recommendations (user_id, product_id, score, model_name)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (user_id, product_id, model_name)
                DO UPDATE SET
                    score = EXCLUDED.score,
                    created_at = CURRENT_TIMESTAMP;
                """,
                (user_id, product_id, score, MODEL_NAME),
            )


def run_recommendation_pipeline(top_k: int = 3) -> None:
    """Veriyi çeker, modeli değerlendirir, öneri üretir ve veritabanına kaydeder."""
    df = load_interactions()
    if df.empty:
        print("interactions tablosunda veri bulunamadi.")
        return

    evaluate_model(df, top_k=2)

    user_item, sim_df = build_similarity_matrix(df)
    total_saved = 0

    for user_id in user_item.index:
        recs = generate_user_recommendations(
            user_id=int(user_id),
            user_item=user_item,
            sim_df=sim_df,
            top_k=top_k,
        )
        if recs:
            save_recommendations_to_db(int(user_id), recs)
            total_saved += len(recs)
            print(f"Kullanici {user_id} icin oneriler kaydedildi: {recs}")

    print(f"Tamamlandi. Toplam {total_saved} oneri veritabanina yazildi.")


if __name__ == "__main__":
    run_recommendation_pipeline(top_k=3)