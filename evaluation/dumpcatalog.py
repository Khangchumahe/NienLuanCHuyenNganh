import json
import os
import sqlite3
import sys

def sync_dataset(file_path, name_to_id, id_to_prod):
    if not os.path.exists(file_path):
        print(f"Bỏ qua (không thấy file): {file_path}")
        return

    with open(file_path, "r", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    updated_count = 0
    missing_names = []

    for r in rows:
        lbl = r.get("labels", {})
        b_name = lbl.get("base_product")
        if b_name is not None:
            if b_name in name_to_id:
                real_id = name_to_id[b_name]
                if lbl.get("base_product_id") != real_id:
                    print(f"[{os.path.basename(file_path)}] {r['id']}: Cập nhật base_product_id {lbl.get('base_product_id')} -> {real_id} ('{b_name}')")
                    lbl["base_product_id"] = real_id
                    updated_count += 1
            elif lbl.get("base_product_id") is not None:
                # Chỉ báo lỗi nếu câu này không phải case test "tên không tồn tại"
                missing_names.append(f"{r['id']}: Không tìm thấy '{b_name}' trong store.db")

    if missing_names:
        print("CẢNH BÁO TÊN KHÔNG KHỚP DB:")
        for m in missing_names:
            print("  -", m)
        sys.exit(1)

    with open(file_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"Đã đồng bộ {os.path.basename(file_path)}: {len(rows)} câu (cập nhật {updated_count} ID).")

def main():
    db_path = os.environ.get("AURA_DB_PATH") or r"D:\NienLuan_origin\database\store.db"
    if not os.path.exists(db_path):
        print(f"Không tìm thấy DB tại: {db_path}")
        sys.exit(1)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    products = [dict(r) for r in conn.execute("SELECT * FROM products").fetchall()]
    variants = [dict(r) for r in conn.execute("SELECT * FROM product_variants").fetchall()]

    os.makedirs("../reports", exist_ok=True)
    with open("../reports/catalog_dump.json", "w", encoding="utf-8") as f:
        json.dump({"products": products, "variants": variants}, f, ensure_ascii=False, indent=2)

    id_to_prod = {p["id"]: p for p in products}
    name_to_id = {p["name"].strip(): p["id"] for p in products}

    print(f"Products dump: {len(products)} | Variants dump: {len(variants)}")
    sync_dataset(r"D:\NienLuan_origin\evaluation\data\heldout_final.jsonl", name_to_id, id_to_prod)
    sync_dataset(r"D:\NienLuan_origin\evaluation\data\dev_v5.jsonl", name_to_id, id_to_prod)
    print("Đối chiếu & đồng bộ catalog với seed hoàn tất 100%!")

if __name__ == "__main__":
    main()