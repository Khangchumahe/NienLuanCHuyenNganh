"""Narrow deterministic checks for generated catalog facts.

Not a semantic faithfulness judge. Only inspect typed, verified business fields;
never treat a customer budget, review, history or arbitrary prompt text as fact.
"""
from decimal import Decimal, InvalidOperation
import re

from services.rag_rules import fold, format_price, selling_price

_MONEY_CLAIM = re.compile(
    r"(?<![\w.,])(?P<number>\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d{1,2})?)"
    r"\s*(?P<unit>triệu|trieu|nghìn|nghin|ngàn|ngan|vnđ|vnd|đồng|dong|đ|k|tr)(?!\w)",
    re.IGNORECASE,
)


def money_claims(text):
    """Explicit VND amounts; do not interpret bare numbers, sizes or kg."""
    for match in _MONEY_CLAIM.finditer(text):
        number = match["number"]
        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", number):
            number = re.sub(r"[.,]", "", number)
        else:
            number = number.replace(",", ".")
        unit = fold(match["unit"])
        scale = 1000000 if unit in ("trieu", "tr") else 1000 if unit in ("nghin", "ngan", "k") else 1
        try:
            yield Decimal(number) * scale
        except InvalidOperation:
            continue


def _amount(value):
    if type(value) not in (int, float, Decimal):
        return None
    try:
        amount = Decimal(str(value))
        return amount if amount.is_finite() and amount >= 0 else None
    except InvalidOperation:
        return None


def _catalog_template(result, *, outfit=False):
    products = result.get("products") or []
    status = result.get("status")
    if not products:
        if status in ("CLARIFY", "CLARIFY_GENDER"):
            return result.get("clarification") or "Bạn muốn tìm loại trang phục nào ạ?"
        if status == "OUT_OF_STOCK":
            return "Các mẫu khớp yêu cầu hiện đã hết hàng."
        return "Mình chưa tìm được món phối phù hợp đang còn hàng." if outfit else "Mình chưa tìm được mẫu phù hợp với yêu cầu."
    heading = ("Mình chưa có mẫu khớp chính xác dịp mặc; đây là các lựa chọn gần nhất."
               if status == "NEAR_MATCH" else "Mình gợi ý các mẫu phối cùng:" if outfit
               else "Theo dữ liệu cửa hàng, mình tìm được:")
    lines = [heading]
    for product in products[:3]:
        if "name" in product and _amount(product.get("price")) is not None:
            lines.append(f"• {product['name']} — {format_price(selling_price(product))}.")
    if result.get("size_note"):
        lines.append(result["size_note"])
    return "\n".join(lines)


def _sku_template(stock):
    sku = stock["sku"]
    status = stock.get("status")
    if status == "NO_MATCH":
        return f"Mình chưa tìm thấy mã SKU {sku}. Bạn kiểm tra lại mã trên trang sản phẩm nhé."
    if status == "NO_VARIANT":
        return f"Mã SKU {sku} không khớp màu hoặc size bạn hỏi."
    variants = stock.get("variants") or []
    if status in ("IN_STOCK", "OUT_OF_STOCK") and len(variants) == 1:
        variant = variants[0]
        quantity = int(variant["stock_quantity"])
        label = f"{variant['name']} — mã SKU {sku}, màu {variant['color']}, size {variant['size']}"
        return f"{label}: còn {quantity} chiếc." if quantity > 0 else f"{label}: hiện hết hàng."
    return f"Mình chưa xác nhận được tồn kho của mã SKU {sku}."


def _named_stock_template(stock):
    status = stock.get("status")
    if status in ("NO_MATCH", "NO_VARIANT"):
        # The public lookup supplies a server-generated explanation.
        return stock.get("message") or "Mình chưa tìm thấy biến thể bạn hỏi."
    variants = stock.get("variants") or []
    if status not in ("IN_STOCK", "OUT_OF_STOCK") or not variants:
        return "Mình chưa xác nhận được tồn kho của mẫu bạn hỏi."
    lines = ["Tồn kho theo dữ liệu cửa hàng:"]
    for variant in variants[:8]:
        quantity = int(variant["stock_quantity"])
        label = f"{variant['name']} — màu {variant['color']}, size {variant['size']}"
        availability = f"còn {quantity} chiếc" if quantity > 0 else "hết hàng"
        lines.append(f"• {label}: {availability}.")
    if len(variants) > 8:
        lines.append("Bạn cho mình màu hoặc size cụ thể để kiểm tra thêm các biến thể khác nhé.")
    return "\n".join(lines)


def _product_amounts(product):
    return {amount for field in ("price", "discount_price")
            if (amount := _amount(product.get(field))) is not None}


def _has_named_price_conflict(answer, products):
    """Check explicit lines of the form '<exact product name>: <price>'.

    Do not infer entity attribution for free prose or a line naming more than
    one product. A price from a different retrieved product cannot validate
    an explicitly attributed price.
    """
    names = {}
    for product in products:
        name = str(product.get("name") or "").strip()
        if name:
            names.setdefault(name.casefold(), set()).update(_product_amounts(product))
    for line in answer.splitlines():
        line = line.strip().lstrip("•*- ").strip()
        line = re.sub(r"^\d+[.)]\s+", "", line)
        line = line.replace("**", "")
        for name, allowed in sorted(names.items(), key=lambda item: -len(item[0])):
            match = re.match(re.escape(name) + r"\s*[:—–-]\s*(.+)$", line, re.IGNORECASE)
            if not match:
                continue
            tail = match[1]
            if any(other in tail.casefold() for other in names):
                break  # ambiguous multiple-product comparison
            if any(amount not in allowed for amount in money_claims(tail)):
                return True
            break
    return False


def verify_catalog_answer(answer, evidence):
    """Return text and non-sensitive provenance; no network or second model call."""
    context = evidence.get("answer_context") or {}
    policy = context.get("verified_policy")
    if (evidence.get("intent") == "STORE_POLICY" and evidence.get("outcome") == "OK"
            and isinstance(policy, str) and policy.strip()):
        return policy, {"status": "replaced", "reasons": ["verified_policy_template"]}
    stock = context.get("verified_stock")
    if isinstance(stock, dict) and stock.get("sku"):
        # Exact SKU lookup is fully structured; render the authoritative fact
        # rather than attempting to recognize every paraphrase of a stock claim.
        return _sku_template(stock), {"status": "replaced", "reasons": ["exact_sku_template"]}
    if isinstance(stock, dict) and stock.get("status") in (
        "IN_STOCK", "OUT_OF_STOCK", "NO_MATCH", "NO_VARIANT",
    ):
        return _named_stock_template(stock), {"status": "replaced", "reasons": ["named_stock_template"]}
    result = context.get("verified_search")
    outfit = False
    if not isinstance(result, dict):
        result = context.get("outfit")
        outfit = True
    if not isinstance(result, dict):
        return answer, {"status": "not_applicable", "reasons": []}
    products = result.get("products") or []
    if not products and (result.get("status") in ("NO_MATCH", "OUT_OF_STOCK", "CLARIFY", "CLARIFY_GENDER")
                         or (outfit and result.get("found") is False)):
        return _catalog_template(result, outfit=outfit), {
            "status": "replaced", "reasons": ["empty_catalog_template"],
        }
    claims = list(money_claims(answer))
    if not claims:
        return answer, {"status": "no_explicit_price", "reasons": []}
    allowed = set().union(*(_product_amounts(row) for row in products))
    if any(amount not in allowed for amount in claims):
        return _catalog_template(result, outfit=outfit), {
            "status": "replaced", "reasons": ["unsupported_price_amount"],
        }
    if _has_named_price_conflict(answer, products):
        return _catalog_template(result, outfit=outfit), {
            "status": "replaced", "reasons": ["misattributed_named_price"],
        }
    # Membership in the price set is not proof of general semantic correctness.
    return answer, {"status": "no_checked_conflict", "reasons": []}
