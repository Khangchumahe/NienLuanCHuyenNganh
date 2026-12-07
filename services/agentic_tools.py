"""
Các hàm nghiệp vụ (Python Tools) kết nối CSDL SQLite store.db cho Agentic RAG.
Có Type Annotations + docstring rõ ràng để Google GenAI SDK tự sinh Function Schema.

Nâng cấp so với bản cũ:
- db_search_products: tách từ khóa, mở rộng từ đồng nghĩa (thể thao -> năng động...),
  chấm độ phủ từ khóa, áp ngưỡng gợi ý / hỏi làm rõ / không tìm thấy.
- db_recommend_size (MỚI): gợi ý size từ chiều cao/cân nặng, đối chiếu tồn kho thật.
- db_suggest_outfit (MỚI): gợi ý món phối cùng (cross-sell) cùng phong cách.
- Tất cả tool trả về dict (ổn định hơn với Function Response của Gemini).
"""
from collections import defaultdict
import re
import unicodedata
from typing import Dict, Any, List, Optional
from database.db import get_db_connection
from services.rag_rules import (
    available_variants, base_product_name, detect_category_hint as _detect_category_hint,
    detect_gender as _detect_gender, expand_term_groups as _expand_term_groups,
    fold, matching_sizes, matching_variants, nearest_size, normalize_size,
    requested_fabrics, size_guide_rows, valid_measurements,
)

# ---------------------------------------------------------------- tiện ích
PRODUCT_MATCH_THRESHOLD = 0.6
PRODUCT_CLARIFY_THRESHOLD = 0.4
CATALOG_CANDIDATE_LIMIT = 150

OCCASION_GROUPS = {
    "công sở": ("cong so", "van phong", "di lam"),
    "dự tiệc": ("du tiec", "tiec nhe", "su kien", "da hoi"),
    "du lịch": ("du lich", "di phuot", "di choi xa", "di bien"),
    "hằng ngày": ("hang ngay", "dao pho", "di choi"),
}


def _occasion_terms(occasion):
    folded = fold(occasion)
    for name, aliases in OCCASION_GROUPS.items():
        if folded == fold(name) or folded in aliases:
            return aliases
    return (folded,) if folded else ()


def _norm(text: Any) -> str:
    return unicodedata.normalize("NFC", str(text or "")).lower().strip()


# Compatibility alias for the existing order-lookup regression seam. It is the
# shared database connection function, with no agentic-specific setup.
_connect = get_db_connection


def _run_search(conn, category: str, terms: List[Any], max_price: float,
                limit: int, in_stock_only: bool,
                gender_hint: Optional[str] = None,
                cat_hint: Optional[str] = None, size: str = "", color: str = "",
                full_results: bool = False, fabrics=(), occasion: str = "",
                hard_match: bool = False, min_price=None, exclusive_price=False,
                product_type="", gender_only=False, stock_bounds=None,
                exact_material=False) -> List[Dict[str, Any]]:
    params: List[Any] = []
    term_groups = [
        [fold(term) for term in group if fold(term)]
        if isinstance(group, (list, tuple)) else [fold(group)]
        for group in terms
    ]
    term_groups = [group for group in term_groups if group]
    if term_groups:
        per_term = ("(CASE "
                    "WHEN fold_vn(p.name) LIKE ? THEN 4 "
                    "WHEN fold_vn(c.name) LIKE ? THEN 3 "
                    "WHEN fold_vn(p.style) LIKE ? THEN 2 "
                    "WHEN fold_vn(p.material) LIKE ? THEN 1 "
                    "ELSE 0 END)")
        group_scores = []
        weighted_scores = []
        for group in term_groups:
            alternatives = []
            for term in group:
                weighted_scores.append(per_term)
                alternatives.append(
                    "(CASE WHEN fold_vn(p.name) LIKE ? "
                    "OR fold_vn(c.name) LIKE ? "
                    "OR fold_vn(p.style) LIKE ? "
                    "OR fold_vn(p.material) LIKE ? THEN 1 ELSE 0 END)"
                )
                params.extend([f"%{term}%"] * 4)
            group_scores.append(f"MAX({', '.join(alternatives)})")
        rank_sql = " + ".join(weighted_scores)
        coverage_sql = " + ".join(group_scores)
        rank_params = params
        coverage_params = [
            f"%{term}%"
            for group in term_groups
            for term in group
            for _ in range(4)
        ]
        params = rank_params + coverage_params
    else:
        rank_sql = "0"
        coverage_sql = "0"

    sql = f"""
        SELECT p.id, p.name, c.name AS category, p.price, p.discount_price,
               p.material, p.style, p.size_guide, p.image_url,
               COALESCE(SUM(pv.stock_quantity), 0) AS total_stock,
               GROUP_CONCAT(DISTINCT CASE WHEN pv.stock_quantity > 0 THEN pv.size END) AS sizes_in_stock,
               GROUP_CONCAT(DISTINCT CASE WHEN pv.stock_quantity > 0 THEN pv.color END) AS colors_in_stock,
               ({rank_sql}) AS rank_score,
               ({coverage_sql}) AS relevance
        FROM products p
        JOIN categories c ON p.category_id = c.id
        LEFT JOIN product_variants pv ON p.id = pv.product_id
        WHERE p.is_published = 1
    """

    # 1. Ràng buộc giới tính nghiêm ngặt (chống gợi ý đầm/váy cho nam)
    if gender_hint == "nam":
        sql += " AND c.name NOT LIKE '%Nữ%'"
    elif gender_hint == "nữ":
        sql += " AND c.name NOT LIKE '%Nam%'"
    if gender_only and gender_hint:
        sql += " AND instr(fold_vn(c.name), ?) > 0"
        params.append(fold(gender_hint))

    # 2. Ràng buộc danh mục (áo, quần, đầm)
    if cat_hint == "sơ mi":
        sql += " AND (fold_vn(p.name) LIKE '%so mi%')"
    elif cat_hint == "áo khoác":
        sql += " AND (c.name LIKE '%Khoác%' OR fold_vn(p.name) LIKE '%khoac%' OR fold_vn(p.name) LIKE '%blazer%')"
    elif cat_hint == "áo":
        sql += " AND (c.name LIKE '%Áo%' OR fold_vn(p.name) LIKE '%ao%') AND c.name NOT LIKE '%Quần%' AND c.name NOT LIKE '%Đầm%'"
    elif cat_hint == "quần":
        sql += " AND (c.name LIKE '%Quần%' OR fold_vn(p.name) LIKE '%quan%') AND c.name NOT LIKE '%Áo%'"
    elif cat_hint == "đầm & váy":
        sql += " AND (c.name LIKE '%Đầm%' OR c.name LIKE '%Váy%' OR fold_vn(p.name) LIKE '%dam%' OR fold_vn(p.name) LIKE '%vay%')"

    if category and cat_hint not in ("sơ mi", "áo khoác", "đầm & váy"):
        sql += " AND fold_vn(c.name) LIKE ?"
        params.append(f"%{fold(category)}%")
    if max_price and max_price > 0:
        sql += " AND COALESCE(p.discount_price, p.price) " + ("< ?" if exclusive_price else "<= ?")
        params.append(max_price)
    if min_price is not None:
        sql += " AND COALESCE(p.discount_price, p.price) >= ?"
        params.append(min_price)
    if product_type:
        sql += " AND catalog_subtype(p.name) = ?"
        params.append(product_type)
    for fabric in fabrics:
        sql += " AND has_fabric(p.material, ?)"
        params.append(fabric)
    if exact_material and len(fabrics) == 1:
        sql += " AND instr(' ' || fold_vn(p.material) || ' ', ' pha ') = 0"
    occasion_terms = _occasion_terms(occasion)
    if occasion_terms:
        sql += " AND (" + " OR ".join(
            "instr(fold_vn(p.style), ?) > 0" for _ in occasion_terms
        ) + ")"
        params.extend(occasion_terms)
    if size or color or stock_bounds:
        sql += " AND EXISTS (SELECT 1 FROM product_variants v WHERE v.product_id = p.id"
        if in_stock_only:
            sql += " AND v.stock_quantity > 0"
        if size:
            sql += " AND normalize_size(v.size) = ?"
            params.append(normalize_size(size))
        if color:
            sql += " AND instr(fold_vn(v.color), ?) > 0"
            params.append(fold(color))
        if stock_bounds:
            sql += " AND v.stock_quantity BETWEEN ? AND ?"
            params.extend(stock_bounds)
        sql += ")"

    sql += " GROUP BY p.id"
    having = []
    if term_groups and not hard_match:
        having.append("relevance > 0")
    if in_stock_only:
        having.append("total_stock > 0")
    if having:
        sql += " HAVING " + " AND ".join(having)
    sql += " ORDER BY relevance DESC, rank_score DESC, total_stock DESC, p.id ASC"
    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    grouped = {}
    for r in rows:
        raw_score = r.get("relevance", 0)
        if term_groups and raw_score > 0:
            r["relevance"] = round(min(1.0, raw_score / len(term_groups)), 4)
        else:
            r["relevance"] = 1.0 if category else 0.0
        if hard_match:
            r["relevance"] = max(r["relevance"], PRODUCT_MATCH_THRESHOLD)
        r.pop("rank_score", None)
        if "name" not in r:
            continue
        r["name"] = base_product_name(r["name"])
        key = (r["category"], fold(r["name"]))
        row_colors = [
            value.strip() for value in (r.get("colors_in_stock") or "").split(",")
            if value.strip()
        ]
        if key not in grouped:
            grouped[key] = {
                **r,
                "product_ids": [r["id"]],
                "available_colors": row_colors,
                "sizes_in_stock": [],
            }
            continue
        current = grouped[key]
        current["product_ids"].append(r["id"])
        current["available_colors"].extend(row_colors)
        current["total_stock"] += r["total_stock"]
        if r["relevance"] > current["relevance"]:
            for field in ("id", "price", "discount_price", "material", "style", "size_guide", "image_url", "relevance"):
                current[field] = r[field]

    if not grouped:
        return rows

    results = list(grouped.values())
    for result in results:
        result["available_colors"] = list(dict.fromkeys(result["available_colors"]))
        if color:
            result["available_colors"] = [
                value for value in result["available_colors"]
                if fold(color) in fold(value)
            ]
        result["product_ids"] = list(dict.fromkeys(result["product_ids"]))
    if not full_results:
        results = results[:max(1, min(int(limit or 4), 8))]
    return results


# ---------------------------------------------------------------- TOOLS
def _db_search_products_core(category: str = "", keyword: str = "", max_price: float = 0.0,
                       limit: int = 4, in_stock_only: bool = True, size: str = "",
                       color: str = "", height_cm: Optional[float] = None,
                       weight_kg: Optional[float] = None, material: str = "",
                       occasion: str = "", _result_cap: int = 5,
                       _full_results: bool = False, _rules: bool = False,
                       min_price=None, exclusive_price=False, product_type="", stock_bounds=None,
                       exact_material=False) -> Dict[str, Any]:
    """Tìm sản phẩm thời trang. category: loại đồ (vd 'áo nam', 'quần nam', 'đầm nữ', 'áo khoác').
    keyword: phong cách / dịp / chất liệu (vd 'thể thao', 'công sở', 'linen'). occasion: dịp mặc phải khớp style trong catalog.
    max_price: giá tối đa VNĐ (0 = không giới hạn).
    size, color: biến thể yêu cầu. height_cm, weight_kg: số đo. material: chất liệu khách yêu cầu.
    Trả về OK, CLARIFY, NO_MATCH hoặc OUT_OF_STOCK theo dữ liệu."""
    conn = get_db_connection()
    try:
        from services.rag_rules import catalog_subtype
        conn.create_function('catalog_subtype', 1, catalog_subtype)
        conn.execute("BEGIN")
        combined_text = f"{category} {keyword}".strip()
        gender_hint = _detect_gender(combined_text)
        cat_hint = _detect_category_hint(combined_text)

        term_groups = _expand_term_groups(keyword)
        fabrics = requested_fabrics(material or keyword)
        hard_match = _rules and bool(category or fabrics or size or color)
        if not term_groups and not category and not hard_match:
            return {
                "status": "CLARIFY",
                "found": False,
                "count": 0,
                "score": 0.5,
                "instruction": "Hỏi khách một câu về loại trang phục, phong cách, dịp hoặc ngân sách.",
                "products": [],
            }

        has_measurements = height_cm is not None or weight_kg is not None
        search_options = {"full_results": _full_results, "hard_match": hard_match,
                          "min_price": min_price, "exclusive_price": exclusive_price,
                          "product_type": product_type, "gender_only": _rules,
                          "stock_bounds": stock_bounds, "exact_material": exact_material}
        if size or color or has_measurements:
            search_options.update(size=size, color=color, full_results=_full_results or has_measurements)
        if fabrics:
            search_options["fabrics"] = fabrics
        specificity = 1.0 if hard_match or category or cat_hint or len(term_groups) > 1 else 0.5
        variants_by_product = defaultdict(list)
        if has_measurements:
            for variant in conn.execute("""
                SELECT v.product_id, v.color, v.size, v.stock_quantity
                FROM product_variants v JOIN products p ON p.id = v.product_id
                WHERE p.is_published = 1
            """):
                variants_by_product[variant["product_id"]].append(variant)

        def search(stock_only, occasion_filter=occasion):
            rows = _run_search(
                conn, category, term_groups, max_price, limit, stock_only,
                gender_hint, cat_hint, occasion=occasion_filter, **search_options
            )
            results = []
            for row in rows:
                if has_measurements:
                    fits = matching_sizes(row.get("size_guide"), height_cm, weight_kg)
                    if size:
                        fits = [fit for fit in fits if fit == normalize_size(size)]
                    if not fits:
                        continue
                    grouped_variants = [
                        variant for product_id in row.get("product_ids", [row["id"]])
                        for variant in variants_by_product[product_id]
                    ]
                    variants = matching_variants(grouped_variants, fits, color)
                    if stock_only:
                        variants = [v for v in variants if v["stock_quantity"] > 0]
                    if not variants:
                        continue
                    row = {**row, "fit_sizes": list(dict.fromkeys(normalize_size(v["size"]) for v in variants))}
                results.append({**row, "relevance": round(row["relevance"] * specificity, 4)})
            return results

        rows = search(in_stock_only)
        best_score = max((row["relevance"] for row in rows), default=0.0)
        matches = [
            row for row in rows
            if row["relevance"] >= PRODUCT_MATCH_THRESHOLD
        ][:min(max(int(limit or 3), 1), max(1, min(int(_result_cap), 150)))]

        if not matches and occasion:
            nearest_rows = search(in_stock_only, occasion_filter="")
            nearest_matches = [
                row for row in nearest_rows
                if row["relevance"] >= PRODUCT_MATCH_THRESHOLD
            ][:min(max(int(limit or 3), 1), max(1, min(int(_result_cap), 150)))]
            if nearest_matches:
                return {
                    "status": "NEAR_MATCH", "found": True,
                    "count": len(nearest_matches), "score": max(row["relevance"] for row in nearest_matches),
                    "occasion_match": False,
                    "instruction": "Không có mẫu khớp chính xác dịp mặc; nói rõ đây là lựa chọn gần nhất.",
                    "products": nearest_matches,
                }

        if matches:
            return {
                "status": "OK",
                "found": True,
                "count": len(matches),
                "score": best_score,
                "instruction": "Chỉ giới thiệu các sản phẩm trong products, không thêm mẫu khác.",
                "products": matches,
            }
        if in_stock_only and any(row["relevance"] >= PRODUCT_MATCH_THRESHOLD for row in search(False)):
            return {
                "status": "OUT_OF_STOCK", "found": False, "count": 0,
                "score": best_score, "products": [],
            }
        if best_score >= PRODUCT_CLARIFY_THRESHOLD:
            return {
                "status": "CLARIFY",
                "found": False,
                "count": 0,
                "score": best_score,
                "instruction": "Không gợi ý sản phẩm. Hỏi một câu để làm rõ yêu cầu.",
                "products": [],
            }
        return {
            "status": "NO_MATCH",
            "found": False,
            "count": 0,
            "score": best_score,
            "instruction": "Không gợi ý sản phẩm thay thế. Báo chưa có mẫu phù hợp.",
            "products": [],
        }
    finally:
        conn.close()


def db_search_products(category: str = "", keyword: str = "", max_price: float = 0.0,
                       limit: int = 4, in_stock_only: bool = True, size: str = "",
                       color: str = "", height_cm: Optional[float] = None,
                       weight_kg: Optional[float] = None, material: str = "",
                       occasion: str = "", min_price: Optional[float] = None,
                       exclusive_price: bool = False) -> Dict[str, Any]:
    """Tool public; giữ giới hạn đầu ra nhỏ cho hội thoại với LLM."""
    return _db_search_products_core(
        category=category, keyword=keyword, max_price=max_price, limit=limit,
        in_stock_only=in_stock_only, size=size, color=color,
        height_cm=height_cm, weight_kg=weight_kg, material=material,
        occasion=occasion, _result_cap=5, min_price=min_price, exclusive_price=exclusive_price,
    )


def _search_catalog_candidates(**filters):
    """Internal bounded candidate pool for reranking, never a Gemini tool.

    Keep public db_search_products output capped at five. Apply SQL and size
    eligibility before the larger internal cutoff; the caller selects Top-3.
    """
    return _db_search_products_core(
        **filters, limit=CATALOG_CANDIDATE_LIMIT, _result_cap=CATALOG_CANDIDATE_LIMIT,
        _full_results=True,
    )


def db_search_products_from_rules(question: str, limit: int = 5) -> Dict[str, Any]:
    """Run raw Vietnamese text through deterministic rules, then catalog SQL."""
    from services.rag_rules import catalog_query, catalog_subtype, detect_category_hint, query_constraints, requested_stock_bounds
    constraints = query_constraints(question)
    from services.rag_rules import missing_context_question
    clarification = missing_context_question(question)
    if clarification:
        return {'status':'CLARIFY','found':False,'products':[],
                'instruction':clarification}
    category = detect_category_hint(question) or ""
    fabrics = requested_fabrics(question)
    stock_min, stock_max = requested_stock_bounds(question)
    subtype = catalog_subtype(question)
    return _db_search_products_core(
        category=category,
        keyword=catalog_query(question).strip(),
        max_price=constraints["price_upper"] or 0,
        min_price=constraints["price_lower"],
        exclusive_price=constraints["price_upper_exclusive"],
        product_type=subtype if subtype != 'ao_khoac' else '',
        exact_material=bool(re.search(r'\bnguyen chat\b|\b100\s*%', fold(question))),
        limit=max(1, min(int(limit or 5), 150)),
        in_stock_only=stock_min > 0,
        stock_bounds=(stock_min, stock_max) if stock_max is not None else None,
        size=constraints["size"],
        color=constraints["color"],
        material=" ".join(fabrics),
        occasion="",
        _full_results=True,
        _result_cap=150,
        _rules=True,
    )


def _find_public_product(conn, product_name):
    name = fold(product_name).strip()
    if not name:
        return None
    rows = conn.execute(
        """SELECT id, name, category_id, style, size_guide FROM products
           WHERE is_published = 1 AND instr(fold_vn(name), ?) > 0
           ORDER BY (fold_vn(name) = ?) DESC, id LIMIT 2""",
        (name, name),
    ).fetchall()
    if rows and (len(rows) == 1 or fold(rows[0]["name"]) == name != fold(rows[1]["name"])):
        return rows[0]
    return None


def db_stock_for_products(product_ids):
    """Return only public products and current variants, in card order."""
    if not product_ids:
        return []
    placeholders = ", ".join("?" for _ in product_ids)
    conn = get_db_connection()
    try:
        rows = conn.execute(f"""
            SELECT p.id, p.name, v.color, v.size, v.stock_quantity
            FROM products p LEFT JOIN product_variants v ON v.product_id = p.id
            WHERE p.is_published = 1 AND p.id IN ({placeholders})
            ORDER BY v.id
        """, product_ids)
        products = {}
        for row in rows:
            product = products.setdefault(row["id"], {"id": row["id"], "name": row["name"], "variants": []})
            if row["stock_quantity"] is not None:
                product["variants"].append(dict(row))
        return [products[product_id] for product_id in product_ids if product_id in products]
    finally:
        conn.close()


def db_stock_by_sku(sku):
    conn = get_db_connection()
    try:
        row = conn.execute("""
            SELECT p.name, v.color, v.size, v.stock_quantity
            FROM product_variants v JOIN products p ON p.id = v.product_id
            WHERE p.is_published = 1 AND v.sku = ? COLLATE NOCASE
        """, (sku,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def db_check_variant_stock(product_name: str, color: str = "", size: str = "") -> Dict[str, Any]:
    """Kiểm tra tồn kho theo màu và size của một mẫu đang hiển thị."""
    conn = get_db_connection()
    try:
        conn.execute("BEGIN")
        product = _find_public_product(conn, product_name)
        if product is None:
            return {"status": "NO_MATCH", "found": False, "message": "Cửa hàng chưa tìm thấy mẫu theo tên bạn nêu. Bạn kiểm tra lại tên sản phẩm giúp mình nhé."}
        sql = """
            SELECT p.name, pv.sku, pv.color, pv.size, pv.stock_quantity,
                   COALESCE(p.discount_price, p.price) AS current_price
            FROM product_variants pv
            JOIN products p ON pv.product_id = p.id
            WHERE p.id = ? AND p.is_published = 1
        """
        params: List[Any] = [product["id"]]
        if color:
            sql += " AND instr(fold_vn(pv.color), ?) > 0"
            params.append(fold(color))
        if size:
            sql += " AND normalize_size(pv.size) = ?"
            params.append(normalize_size(size))
        rows = conn.execute(sql, params).fetchall()
        if not rows:
            return {"status": "NO_VARIANT", "found": False, "message": f"Mẫu {product['name']} không có màu hoặc size bạn hỏi."}
        status = "IN_STOCK" if any(row["stock_quantity"] > 0 for row in rows) else "OUT_OF_STOCK"
        return {"status": status, "found": True, "variants": [dict(r) for r in rows]}
    finally:
        conn.close()


def db_recommend_size(height_cm: float, weight_kg: float, gender: str = "",
                      product_name: str = "", color: str = "") -> Dict[str, Any]:
    """Đối chiếu số đo (cm, kg) với bảng size và tồn kho của mẫu được nêu."""
    if not valid_measurements(height_cm, weight_kg):
        return {
            "invalid_measurements": True,
            "recommended_size": None,
            "note": "Bạn kiểm tra lại chiều cao và cân nặng giúp mình nhé.",
        }
    conn = get_db_connection()
    try:
        conn.execute("BEGIN")
        product = _find_public_product(conn, product_name)
        if product is None:
            return {"recommended_size": None, "note": "Bạn muốn đối chiếu số đo với mẫu nào trong cửa hàng ạ?"}
        fits = matching_sizes(product["size_guide"], height_cm, weight_kg)
        approximate = False
        if not fits:
            by_height = matching_sizes(product["size_guide"], height_cm, None)
            by_weight = matching_sizes(product["size_guide"], None, weight_kg)
            closest = nearest_size(size_guide_rows(product["size_guide"]), height_cm, weight_kg) if by_height and by_weight else None
            if not closest:
                return {"status": "NO_MATCH", "recommended_size": None,
                        "note": f"Mình chưa xác nhận được size theo bảng của {product['name']}."}
            fits = [closest]
            approximate = True
        variants = conn.execute(
            "SELECT size, color, stock_quantity FROM product_variants WHERE product_id = ?", (product["id"],)
        ).fetchall()
    finally:
        conn.close()
    in_stock = list(dict.fromkeys(normalize_size(v["size"]) for v in available_variants(variants, fits, color)))
    recommended = in_stock[0] if in_stock else fits[0]
    sizes = ", ".join(fits)
    color_context = f" với màu {color}" if color else ""
    fit_label = "Size tham khảo" if approximate else "Size phù hợp"
    availability = (
        f"{fit_label} còn hàng{color_context}: {', '.join(in_stock)}."
        if in_stock else f"{fit_label} hiện hết hàng hoặc chưa có{color_context}."
    )
    note = f"Theo bảng size của {product['name']}, size khớp số đo là {sizes}."
    if approximate:
        note = (
            f"Với {height_cm:g} cm và {weight_kg:g} kg, bạn có thể thử size {recommended} của {product['name']}. "
            f"Chiều cao khớp {', '.join(by_height)}, cân nặng khớp {', '.join(by_weight)}."
        )
    return {
        "status": "MEASUREMENT_CONFLICT" if approximate else "OK",
        "recommended_size": recommended,
        "matching_sizes": fits,
        "sizes_in_stock": in_stock,
        "note": f"{note} {availability}",
    }


def outfit_request_tail(question):
    """Return the requested companion text, excluding the base product name."""
    parts = re.split(r'\b(?:phoi|mac cung|voi|mix)\b', fold(question).strip(), maxsplit=2)
    return parts[-1].strip() if len(parts) > 1 and (parts[0].strip() or len(parts) == 3) else ''


def outfit_family(category):
    name = fold(category)
    return next((family for term, family in (('khoac', 'outerwear'), ('quan', 'bottom'),
                ('dam', 'dress'), ('vay', 'dress'), ('ao', 'top')) if term in name), '')


def db_suggest_outfit(product_name: str, limit: int = 3, companion_request: str = "") -> Dict[str, Any]:
    """Gợi ý các món phối cùng (khác loại, cùng phong cách, còn hàng) với một sản phẩm đã chọn để bán kèm."""
    conn = get_db_connection()
    try:
        conn.execute("BEGIN")
        base = _find_public_product(conn, product_name)
        if not base:
            return {"found": False, "products": [], "message": "Bạn cho mình tên đầy đủ của mẫu cần phối nhé."}

        from services.rag_rules import catalog_subtype
        conn.create_function('outfit_family', 1, outfit_family)
        conn.create_function('catalog_subtype', 1, catalog_subtype)
        base_category = conn.execute('SELECT name FROM categories WHERE id=?', (base['category_id'],)).fetchone()[0]
        # The raw tail may be the base item itself ("phối đồ với <tên mẫu>").
        # Do not classify that name as a requested companion category.
        request = re.sub(r"(?<!\w)" + re.escape(fold(base["name"])) + r"(?!\w)", " ",
                         fold(companion_request)).strip()
        compatible = {'outerwear': ('top', 'bottom'), 'top': ('bottom', 'dress'),
                      'bottom': ('top',), 'dress': ('outerwear',)}.get(outfit_family(base_category), ())
        targets = set()
        if re.search(r'\bao khoac\b', request):
            targets.add('outerwear')
        if re.search(r'\b(?:ao(?! khoac)|so mi|blouse)\b', request):
            targets.add('top')
        if re.search(r'\bquan\b', request):
            targets.add('bottom')
        if re.search(r'\b(?:vay|dam)\b', request):
            targets.add('dress')
        targets = sorted(targets or compatible)
        if not targets:
            return {'found': False, 'products': [], 'base_product': base['name']}
        subtype = catalog_subtype(request) if len(targets) == 1 else ''
        same_style = bool(re.search(r'\bcung phong cach\b', request))
        # Soft occasion preferences affect rank only. Read them from the
        # requested companion text, never from the base product's name.
        style_cues = {
            'hang ngay': ('hang ngay', 'thuong ngay'),
            'di lam': ('cong so', 'van phong'), 'cong so': ('cong so', 'van phong'),
            'di choi': ('di choi', 'dao pho'), 'dao pho': ('dao pho', 'di choi'),
            'di bien': ('di bien', 'du lich'), 'du tiec': ('tiec', 'su kien'),
        }
        style_terms = tuple(dict.fromkeys(term for cue, terms in style_cues.items()
                                         if cue in request for term in terms))

        def fetch():
            sql = """
                SELECT p.id, p.name, c.name AS category, p.price, p.discount_price, p.style, p.image_url,
                       COALESCE(SUM(pv.stock_quantity), 0) AS total_stock
                FROM products p
                JOIN categories c ON p.category_id = c.id
                LEFT JOIN product_variants pv ON p.id = pv.product_id
                WHERE p.is_published = 1 AND p.category_id != ?
            """
            params: List[Any] = [base["category_id"]]
            sql += f" AND outfit_family(c.name) IN ({','.join('?' for _ in targets)})"
            params.extend(targets)
            if subtype and subtype != 'ao_khoac':
                sql += " AND catalog_subtype(p.name) = ?"
                params.append(subtype)
            gender = _detect_gender(base["name"])
            if gender:
                sql += " AND instr(fold_vn(c.name), ?) = 0"
                params.append("nu" if gender == "nam" else "nam")
            if same_style and base["style"]:
                sql += " AND p.style = ?"
                params.append(base["style"])
            sql += " GROUP BY p.id HAVING total_stock > 0 ORDER BY "
            if style_terms:
                sql += "(" + " OR ".join("instr(fold_vn(p.style), ?) > 0" for _ in style_terms) + ") DESC, "
                params.extend(style_terms)
            sql += "(p.style = ?) DESC, total_stock DESC, p.id ASC LIMIT ?"
            params.append(base['style'])
            params.append(max(1, min(int(limit or 3), 5)))
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

        rows = fetch()
        return {"found": bool(rows), "base_product": base["name"], "products": rows}
    finally:
        conn.close()


def db_lookup_order_for_customer(order_code: str, customer_user_id: Optional[int]) -> Dict[str, Any]:
    """Tra cứu đơn hàng chỉ khi người dùng đã đăng nhập và sở hữu đơn hàng."""
    if customer_user_id is None:
        return {"found": False, "message": "Vui lòng đăng nhập để tra cứu đơn hàng của bạn."}

    conn = _connect()
    try:
        order = conn.execute("""
            SELECT o.* FROM orders o
            JOIN customer_order_links l ON l.order_id = o.id
            WHERE o.order_code = ? AND l.user_id = ?
        """, (order_code.strip(), customer_user_id)).fetchone()
        if not order:
            return {"found": False, "message": "Không tìm thấy đơn hàng của bạn với mã này."}
        items = conn.execute("""
            SELECT p.name, pv.color, pv.size, oi.quantity, oi.unit_price, oi.subtotal
            FROM order_items oi
            JOIN product_variants pv ON oi.variant_id = pv.id
            JOIN products p ON pv.product_id = p.id
            WHERE oi.order_id = ?
        """, (order["id"],)).fetchall()
        history = conn.execute("""
            SELECT old_status, new_status, changed_at
            FROM order_status_history WHERE order_id = ? ORDER BY id ASC
        """, (order["id"],)).fetchall()
        return {
            "found": True,
            "order_code": order["order_code"],
            "status": order["status"],
            "total_amount": order["total_amount"],
            "items": [dict(it) for it in items],
            "timeline": [dict(h) for h in history],
        }
    finally:
        conn.close()


def db_lookup_order(order_code: str) -> Dict[str, Any]:
    """Tra cứu trạng thái đơn hàng của khách đã đăng nhập bằng mã đơn hàng."""
    return db_lookup_order_for_customer(order_code, None)


ALL_TOOLS = [db_search_products, db_check_variant_stock, db_recommend_size,
         db_suggest_outfit, db_lookup_order]
