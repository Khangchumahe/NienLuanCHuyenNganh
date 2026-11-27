from database.db import create_user, get_db_connection


def _admin_client():
    from app import app

    email = "orders-admin@example.test"
    created = create_user(email, "order-admin-test-password", "Orders Admin")
    assert created["success"]
    conn = get_db_connection()
    try:
        user = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        conn.execute("UPDATE users SET role='ADMIN' WHERE id=?", (user["id"],))
        conn.commit()
    finally:
        conn.close()
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = user["id"]
        session["csrf_token"] = "orders-csrf-test-token"
    return client


def _make_order(status="PAID", payment_status="SUCCESS", quantity=1):
    conn = get_db_connection()
    try:
        variant = conn.execute("SELECT id, stock_quantity FROM product_variants ORDER BY id LIMIT 1").fetchone()
        conn.execute("UPDATE product_variants SET stock_quantity=20 WHERE id=?", (variant["id"],))
        cur = conn.execute(
            """INSERT INTO orders
               (order_code,customer_name,customer_phone,customer_address,total_amount,status,payment_method)
               VALUES (?,?,?,?,?,?,?)""",
            (f"TEST-{status}-{payment_status}-{quantity}", "Khách thử nghiệm", "0900000000",
             "Địa chỉ thử nghiệm", 125000 * quantity, status, "ZALOPAY_SANDBOX"),
        )
        order_id = cur.lastrowid
        conn.execute(
            "INSERT INTO order_items (order_id,variant_id,quantity,unit_price,subtotal) VALUES (?,?,?,?,?)",
            (order_id, variant["id"], quantity, 125000, 125000 * quantity),
        )
        conn.execute(
            """INSERT INTO payments
               (order_id,transaction_code,amount,payment_gateway,status)
               VALUES (?,?,?,?,?)""",
            (order_id, f"TX-{order_id}", 125000 * quantity, "ZALOPAY_SANDBOX", payment_status),
        )
        conn.commit()
        return order_id, variant["id"]
    finally:
        conn.close()


def _patch_status(client, order_id, status):
    return client.patch(
        f"/api/admin/orders/{order_id}/status",
        json={"status": status}, headers={"X-CSRF-Token": "orders-csrf-test-token"},
    )


def test_order_status_must_follow_the_next_step_and_history_is_newest_first():
    client = _admin_client()
    order_id, _ = _make_order(status="PAID", payment_status="SUCCESS")

    skipped = _patch_status(client, order_id, "DELIVERED")
    assert skipped.status_code == 409
    assert "SHIPPING" in skipped.json["error"]

    shipping = _patch_status(client, order_id, "SHIPPING")
    assert shipping.status_code == 200
    assert shipping.json["status"] == "SHIPPING"
    backward = _patch_status(client, order_id, "PAID")
    assert backward.status_code == 409
    assert "không thể chuyển" in backward.json["error"].lower()

    delivered = _patch_status(client, order_id, "DELIVERED")
    assert delivered.status_code == 200
    assert _patch_status(client, order_id, "SHIPPING").status_code == 409

    detail = client.get(f"/api/admin/orders/{order_id}").json
    assert detail["order"]["status"] == "DELIVERED"
    assert [row["new_status"] for row in detail["history"]] == ["DELIVERED", "SHIPPING"]


def test_pending_order_cancellation_restores_stock_once_and_requires_pending_payment():
    client = _admin_client()
    order_id, variant_id = _make_order(status="PENDING_PAYMENT", payment_status="PENDING", quantity=2)
    conn = get_db_connection()
    try:
        before = conn.execute("SELECT stock_quantity FROM product_variants WHERE id=?", (variant_id,)).fetchone()[0]
    finally:
        conn.close()

    cancelled = _patch_status(client, order_id, "CANCELLED")
    assert cancelled.status_code == 200
    conn = get_db_connection()
    try:
        after = conn.execute("SELECT stock_quantity FROM product_variants WHERE id=?", (variant_id,)).fetchone()[0]
        payment_status = conn.execute("SELECT status FROM payments WHERE order_id=?", (order_id,)).fetchone()[0]
    finally:
        conn.close()
    assert after == before + 2
    assert payment_status == "CANCELLED"
    assert _patch_status(client, order_id, "CANCELLED").status_code == 409

    unsafe_id, unsafe_variant = _make_order(status="PENDING_PAYMENT", payment_status="SUCCESS", quantity=3)
    conn = get_db_connection()
    try:
        stock_before = conn.execute("SELECT stock_quantity FROM product_variants WHERE id=?", (unsafe_variant,)).fetchone()[0]
    finally:
        conn.close()
    unsafe = _patch_status(client, unsafe_id, "CANCELLED")
    assert unsafe.status_code == 409
    assert "không còn chờ xử lý" in unsafe.json["error"].lower()
    conn = get_db_connection()
    try:
        stock_after = conn.execute("SELECT stock_quantity FROM product_variants WHERE id=?", (unsafe_variant,)).fetchone()[0]
    finally:
        conn.close()
    assert stock_after == stock_before


def test_admin_paid_cancellation_refunds_and_restores_stock_once():
    client = _admin_client()
    order_id, variant_id = _make_order(status="PAID", payment_status="SUCCESS", quantity=2)
    conn = get_db_connection()
    try:
        before = conn.execute("SELECT stock_quantity FROM product_variants WHERE id=?", (variant_id,)).fetchone()[0]
    finally:
        conn.close()
    cancelled = _patch_status(client, order_id, "CANCELLED")
    assert cancelled.status_code == 200
    conn = get_db_connection()
    try:
        after = conn.execute("SELECT stock_quantity FROM product_variants WHERE id=?", (variant_id,)).fetchone()[0]
        payment_status = conn.execute("SELECT status FROM payments WHERE order_id=?", (order_id,)).fetchone()[0]
    finally:
        conn.close()
    assert after == before + 2
    assert payment_status == 'REFUNDED'
    assert _patch_status(client, order_id, 'CANCELLED').status_code == 409


def test_admin_order_detail_is_a_modal_without_the_old_inline_state_dropdown():
    from pathlib import Path

    template = Path("templates/admin_dashboard.html").read_text(encoding="utf-8")
    assert 'id="orderModalOverlay"' in template
    assert 'aria-modal="true"' in template
    assert 'id="closeOrderModal"' in template
    assert "event.key === 'Escape'" in template
    assert "event.target === $('orderModalOverlay')" in template
    assert 'id="orderFinalLabel"' in template
    assert 'id="cancelOrder"' in template
    assert 'id="nextStatus"' not in template
    assert 'id="orderDetail"' not in template
