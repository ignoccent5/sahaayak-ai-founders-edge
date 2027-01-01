from app.main import get_conn, init_db


def seed() -> None:
    init_db()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO founders (name, language, city, business_idea, monthly_budget_inr)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("Lakshmi Devi", "te", "Kakinada", "Home-style millet snacks & pickles", 35000.0),
        )
        founder_id = cur.lastrowid
        conn.execute(
            """
            INSERT INTO inventory_items
                (founder_id, sku, unit_cost_inr, selling_price_inr, stock_qty, reorder_level)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (founder_id, "MILLET-LADDU-250G", 85.0, 140.0, 12, 20),
        )
    print(f"Seeded demo founder_id={founder_id}")


if __name__ == "__main__":
    seed()
