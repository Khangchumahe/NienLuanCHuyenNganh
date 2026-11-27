from database.db import get_db_connection
from services.rag_engine import RAGEngine


def _create_product():
    conn = get_db_connection()
    try:
        category_id = conn.execute("SELECT id FROM categories ORDER BY id LIMIT 1").fetchone()[0]
        cur = conn.execute(
            """INSERT INTO products
               (category_id,name,slug,price,discount_price,material,style,size_guide,description,is_published)
               VALUES (?,?,?,?,?,?,?,?,?,1)""",
            (category_id, "AURA Opaline Shirt", "aura-opaline-live", 310000, None,
             "Cotton", "Everyday", "S: 1m55-1m64 (48-55kg)", "opaline meadow original detail"),
        )
        product_id = cur.lastrowid
        conn.execute(
            "INSERT INTO product_variants (product_id,sku,color,size,stock_quantity) VALUES (?,?,?,?,?)",
            (product_id, "OPALINE-LIVE-S", "Đen", "S", 4),
        )
        conn.commit()
        return product_id
    finally:
        conn.close()


def _chat_result(query):
    from services.agentic_rag import AgenticRAGEngine
    engine = AgenticRAGEngine()
    engine.client = object()  # Stub the configured Gemini path; no network call.
    engine._analyze_request = lambda *_args: {
        "intent": "product_search", "product_type": "áo", "gender": "nam", "style": "opaline",
    }
    engine._generate_answer = lambda *_args: "Mình đã tìm mẫu theo dữ liệu cửa hàng."
    return engine.chat_with_agent(query)


def test_rag_refreshes_catalog_text_and_reads_live_price_stock_and_visibility():
    rag = RAGEngine()
    product_id = _create_product()

    created = rag.retrieve("opaline meadow original", top_k=10)
    assert any(product_id in row.get("product_ids", [row["product_id"]]) for row in created)
    initial_chat = _chat_result("opaline meadow original")
    initial_card = next(card for card in initial_chat["recommended_products"] if product_id in card["product_ids"])
    assert initial_card["price"] == 310000

    conn = get_db_connection()
    try:
        conn.execute("UPDATE products SET description='opaline meadow refreshed' WHERE id=?", (product_id,))
        conn.execute("UPDATE products SET price=125000 WHERE id=?", (product_id,))
        conn.commit()
    finally:
        conn.close()
    updated = rag.retrieve("opaline meadow refreshed", top_k=10)
    product = next(row for row in updated if product_id in row.get("product_ids", [row["product_id"]]))
    assert product["price"] == 125000
    assert not any(product_id in row.get("product_ids", [row["product_id"]]) for row in rag.retrieve("original meadow", top_k=10))
    updated_chat = _chat_result("opaline meadow original")
    updated_card = next(card for card in updated_chat["recommended_products"] if product_id in card["product_ids"])
    assert updated_card["price"] == 125000
    assert updated_card["similarity_score"] != initial_card["similarity_score"]

    conn = get_db_connection()
    try:
        conn.execute("UPDATE product_variants SET color='Trắng',size='XL' WHERE product_id=?", (product_id,))
        conn.commit()
    finally:
        conn.close()
    assert not any(product_id in row.get("product_ids", [row["product_id"]]) for row in rag.retrieve("opaline meadow màu đen", top_k=10))
    live_variant = next(row for row in rag.retrieve("opaline meadow màu trắng size XL", top_k=10)
                        if product_id in row.get("product_ids", [row["product_id"]]))
    assert "Trắng" in live_variant["available_colors"]

    conn = get_db_connection()
    try:
        conn.execute("UPDATE product_variants SET stock_quantity=0 WHERE product_id=?", (product_id,))
        conn.commit()
    finally:
        conn.close()
    assert not any(product_id in row.get("product_ids", [row["product_id"]]) for row in rag.retrieve("opaline meadow refreshed", top_k=10))

    conn = get_db_connection()
    try:
        conn.execute("UPDATE products SET is_published=1 WHERE id=?", (product_id,))
        conn.execute("UPDATE product_variants SET stock_quantity=4 WHERE product_id=?", (product_id,))
        conn.commit()
    finally:
        conn.close()
    from services.product_catalog_service import ProductCatalogService
    class IndexRefreshStub:
        def schedule(self, _reason):
            pass
    deleted_count, archived = ProductCatalogService(IndexRefreshStub()).delete_product(product_id)
    assert deleted_count == 1 and archived is True  # inventory audit rows are preserved
    assert not any(product_id in row.get("product_ids", [row["product_id"]]) for row in rag.retrieve("opaline meadow refreshed", top_k=10))

    conn = get_db_connection()
    try:
        conn.execute("UPDATE product_variants SET stock_quantity=4 WHERE product_id=?", (product_id,))
        conn.execute("UPDATE products SET is_published=0 WHERE id=?", (product_id,))
        conn.commit()
    finally:
        conn.close()
    assert not any(product_id in row.get("product_ids", [row["product_id"]]) for row in rag.retrieve("opaline meadow refreshed", top_k=10))
