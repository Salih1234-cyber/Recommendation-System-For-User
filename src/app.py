from src.db import db_cursor, fetch_df
from src.recommender import run_recommendation_pipeline


def add_interaction(user_id: int, product_id: int, event_type: str) -> None:
    """Yeni bir kullanıcı-ürün etkileşimini PostgreSQL'e ekler."""
    weights = {
        "view": 1.0,
        "cart": 3.0,
        "purchase": 5.0,
    }
    event_clean = event_type.strip().lower()
    if event_clean not in weights:
        raise ValueError("event_type 'view', 'cart' veya 'purchase' olmalidir.")

    weight = weights[event_clean]

    with db_cursor() as cur:
        cur.execute(
            """
            INSERT INTO interactions (user_id, product_id, event_type, weight)
            VALUES (%s, %s, %s, %s);
            """,
            (user_id, product_id, event_clean, weight),
        )
    print(f"Yeni etkilesim eklendi: user_id={user_id}, product_id={product_id}, event={event_clean}")


def show_recommendations(user_id: int | None = None) -> None:
    """Veritabanindaki recommendations tablosunu kullanici ve urun bilgileriyle listeler."""
    base_query = """
        SELECT
            r.user_id,
            u.username,
            p.product_id,
            p.title AS product_title,
            p.category,
            r.score,
            r.model_name,
            r.created_at
        FROM recommendations r
        JOIN users u ON r.user_id = u.user_id
        JOIN products p ON r.product_id = p.product_id
    """

    if user_id is not None:
        query = base_query + " WHERE r.user_id = %s ORDER BY r.score DESC;"
        df = fetch_df(query, params=(user_id,))
    else:
        query = base_query + " ORDER BY r.user_id, r.score DESC;"
        df = fetch_df(query)

    if df.empty:
        print("Gosterilecek oneri kaydi bulunamadi.")
        return

    print("\n=== VERITABANINDAN OKUNAN ONERILER ===")
    print(df.to_string(index=False))


def menu() -> None:
    """Projeyi demo videosunda veya terminalde kolayca test etmek icin basit menu."""
    while True:
        print("\n--- ONERI SISTEMI KONTROL PANELI ---")
        print("1. Yeni etkilesim ekle (interactions tablosuna yaz)")
        print("2. Modeli calistir ve onerileri veritabanina kaydet")
        print("3. Veritabanindaki onerileri listele (tum kullanicilar)")
        print("4. Belirli bir kullanicinin onerilerini listele")
        print("0. Cikis")

        choice = input("Seciminiz: ").strip()

        if choice == "1":
            try:
                u_id = int(input("Kullanici ID (orn. 1): ").strip())
                p_id = int(input("Urun ID (orn. 3): ").strip())
                ev = input("Etkilesim tipi (view / cart / purchase): ").strip()
                add_interaction(u_id, p_id, ev)
            except Exception as exc:
                print(f"Hata: {exc}")

        elif choice == "2":
            run_recommendation_pipeline(top_k=3)

        elif choice == "3":
            show_recommendations()

        elif choice == "4":
            try:
                u_id = int(input("Kullanici ID: ").strip())
                show_recommendations(user_id=u_id)
            except ValueError:
                print("Lutfen gecerli bir tam sayi girin.")

        elif choice == "0":
            print("Cikis yapiliyor...")
            break

        else:
            print("Gecersiz secim, tekrar deneyin.")


if __name__ == "__main__":
    menu()