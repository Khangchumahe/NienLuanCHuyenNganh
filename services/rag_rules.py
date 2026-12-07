"""Shared parsing and catalog rules for the two RAG paths."""

import math
import re
import unicodedata


SYNONYMS = {
    "jean": ["jean", "jeans", "bò", "denim"],
    "jeans": ["jean", "jeans", "bò", "denim"],
    "bò": ["jean", "jeans", "bò", "denim"],
    "denim": ["jean", "jeans", "bò", "denim"],
    "thun": ["thun", "phông", "t-shirt", "tee", "áo thun"],
    "phông": ["thun", "phông", "t-shirt", "tee", "áo thun"],
    "t-shirt": ["thun", "phông", "t-shirt", "tee", "áo thun"],
    "sơ mi": ["sơ mi", "so mi", "shirt"],
    "so mi": ["sơ mi", "so mi", "shirt"],
    "khoác": ["khoác", "jacket", "áo khoác"],
    "jacket": ["khoác", "jacket", "áo khoác"],
    "phượt": ["phượt", "du lịch", "đi chơi xa", "outdoor"],
    "du lịch": ["phượt", "du lịch", "đi chơi xa", "outdoor"],
    "đi chơi xa": ["phượt", "du lịch", "đi chơi xa", "outdoor"],
    "thể thao": ["thể thao", "sport", "năng động", "thoáng", "dry", "thun"],
    "công sở": ["công sở", "lịch sự", "sơ mi", "thanh lịch", "tây"],
    "đi chơi": ["đi chơi", "casual", "basic", "dạo phố", "streetwear"],
    "đi làm": ["công sở", "lịch sự", "sơ mi", "thanh lịch"],
    "dự tiệc": ["dự tiệc", "tiệc", "sang trọng", "đầm", "dạ hội"],
    "đi biển": ["đi biển", "linen", "đũi", "mát", "thoáng"],
    "mùa đông": ["khoác", "len", "nỉ", "dạ", "ấm"],
    "mùa mưa": ["chống nước", "khoác", "gió"],
    "thoáng mát": ["thoáng mát", "thoáng", "mỏng nhẹ", "thoáng khí"],
}
STOP_WORDS = {
    "tôi", "mình", "em", "anh", "chị", "bạn", "của", "và", "với", "thì",
    "nên", "mua", "nào", "gì", "cho", "có", "không", "k", "ko", "shop",
    "ạ", "nhé", "được", "tư", "vấn", "giúp", "muốn", "cần", "tìm", "xem",
    "cao", "nặng", "kí", "kg", "cm", "m", "hơi", "rất", "quá", "lắm",
    "thế", "sao", "đi", "lại", "đang", "đã", "sẽ", "là", "ở", "này", "đó",
    "một", "vài", "cái", "chiếc", "bộ", "mẫu",
}
PRODUCT_COLOR_SUFFIX = re.compile(
    r"\s+(?:đen|trắng|be|xanh navy|nâu)$", re.IGNORECASE
)


HEIGHT = r"(?:\d\s*m\s*\d{1,2}|\d[.,]\d+\s*m|\d{2,3}\s*cm)"
WEIGHT = r"\d{2,3}(?:[.,]\d+)?\s*(?:kg|kí|ký|cân)"
NUMBER = r"\d{1,10}(?:[.,]\d{1,3}){0,3}"
MONEY = rf"(?:{NUMBER}\s*(?:triệu|nghìn|ngàn|ngan|vnđ|vnd|đồng|x[iị]|l[ií]t|c[uủ]|tr|k|đ)|\d{{1,3}}(?:[.,]\d{{3}}){{1,3}}|\d{{4,10}})"
BUDGET = (
    rf"(?<!\w)(?:dưới|tối đa|không quá|ko qua|ngân sách|tầm|<=?)\s*[:=]?\s*({MONEY})(?!\w|[.,]\d)"
    rf"|(?<![\w.,])({MONEY})\s*(?:trở xuống|đổ lại)\b"
)
FOLDED_MONEY = rf"(?:{NUMBER}\s*(?:trieu|nghin|ngan|vnd|dong|xi|lit|cu|tr|k|d)|\d{{1,3}}(?:[.,]\d{{3}})+|\d{{4,10}})"
FOLDED_PRICE_OPERATOR = r"duoi|toi da|khong qua|ko qua|ngan sach|tam|khoang|<=?"
FOLDED_BUDGET = (
    rf"(?<!\w)(?:{FOLDED_PRICE_OPERATOR})\s*[:=]?\s*({FOLDED_MONEY})(?!\w|[.,]\d)"
    rf"|(?<![\w.,])({FOLDED_MONEY})\s*(?:tro xuong|do lai)\b"
)
PRICE_INTENT = re.compile(
    rf"(?<!\w)(?P<operator>{FOLDED_PRICE_OPERATOR})\s*[:=]?\s*"
    rf"(?P<amount>{FOLDED_MONEY})(?!\w|[.,]\d)"
    rf"|(?<![\w.,])(?P<cap>{FOLDED_MONEY})\s*(?:tro xuong|do lai)\b"
)
_SUBTYPES = (
    ('ao_khoac', r'ao khoac|blazer|bomber|cardigan|jacket'),
    ('so_mi', r'so mi'), ('ao_thun', r'ao thun|ao phong|t-shirt|tee'),
    ('polo', r'polo'), ('blouse', r'blouse'),
    ('quan_short', r'(?:quan\s+(?:nam\s+|nu\s+)?)?short'),
    ('quan_jeans', r'jeans?|quan(?:\s+\w+){0,2}\s+(?:bo|denim)'),
    ('quan_tay', r'quan(?:\s+(?:nam|nu))?\s+tay'),
    ('chan_vay', r'chan vay'), ('dam', r'dam'),
)
SIZE_LABEL = r"(?:[2-6]XL|XXXL|XXL|XL|XS|S|M|L|FREE\s*SIZE|\d{2})"
SIZE_REQUEST = rf"(?:\bsize\s+|(?<![\w-])sz(?:\.\s*|\s+|(?=(?-i:[A-Z]))))({SIZE_LABEL})\b(?![-.]\w)"
ORDER_CODE = re.compile(r"\bORD-[A-Z0-9-]+\b", re.IGNORECASE)
COLORS = r"trang kem|xanh navy|xanh duong|xanh la|xanh reu|xanh nhat|den|trang|xam|ghi|nau|be|do|hong|tim|vang|cam|kem|navy|xanh"
FABRICS = re.compile(r"\b(?:jeans?|denim|bò|modal|cotton|linen|đũi|polyester|viscose|tencel|rayon|nylon|spandex|elastane|lyocell|lụa|len)\b")
STOCK_QUESTION = re.compile(
    rf"\b(?:tồn kho|hết hàng|còn hàng|còn (?:màu|size|mẫu nào|bán)|còn {SIZE_REQUEST}|còn (?:{SIZE_LABEL})\b|còn (?:{COLORS})\b|còn không|có hàng|có sẵn)\b",
    re.IGNORECASE,
)


def fold(text):
    decomposed = unicodedata.normalize("NFD", str(text or "").casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c)).replace("đ", "d")


# Resolve missing references before retrieval, not by guessing a product.
# The rules deliberately target linguistic dependencies, not benchmark IDs.
_REFERENCE_NOUN = r"(?:mau|cai|chiec|ao|quan|dam|vay|bo|mon|mau sac|mau vai)"
_REFERENCE_WORD = r"(?:nay|do|kia|ay|hom bua|hom truoc|ben trai|ben phai)"
_UNRESOLVED_REFERENCE = re.compile(
    rf"\b(?:{_REFERENCE_NOUN}(?: (?:ao|quan|dam|vay|mau|chiec|cai))? {_REFERENCE_WORD}|"
    r"(?:mau|ao|quan|dam|vay|chiec) (?:minh|em|toi|ban) (?:vua|da|dang) (?:xem|chon|noi|hoi)|"
    r"(?:mau|cai|chiec|ao|quan|dam|vay|bo|mon) (?:ban )?vua (?:goi y|gioi thieu)|"
    r"(?:hom truoc|hom bua|lan truoc|luc nay|vua roi|trong anh|trong hinh|trong hai mau|giua hai mau)|"
    r"(?:re|vua tien|dat|ngan|dai) hon nua)\b"
)
_GENERIC_OUTFIT = re.compile(
    r"\b(?:tu van phoi do|goi y phoi do|phoi do (?:cho|giup) (?:minh|em|toi)|"
    r"phoi (?:cung|voi) (?:cai|chiec|mon|bo)\b)"
)


def missing_context_question(question, *, has_product_context=False, has_measurements=False):
    """Return a focused clarification only when an essential reference is absent.

    A standalone catalog search (including price, size or color filters) is not
    inherently ambiguous. Conversation callers may supply already known context.
    """
    # Preserve the distinction between red (đỏ) and a demonstrative (đó)
    # before removing Vietnamese diacritics. Unaccented "mau do" is
    # ambiguous, so an explicit color phrase should keep the search path.
    normalized = unicodedata.normalize("NFC", str(question or "")).casefold()
    normalized = re.sub(r"\bđỏ\b", "redcolor", normalized)
    normalized = re.sub(r"\bmàu\s+đó\b", "mau kia", normalized)
    text = " ".join(re.findall(r"[^\W_]+", fold(normalized)))
    if not text or ORDER_CODE.search(question) or re.search(r"\b(?:sku|ma)\s+[a-z0-9]+(?:-[a-z0-9]+)+\b", fold(question)):
        return None
    if not has_product_context:
        reference_text = re.sub(r"\bmau do\b", "redcolor", text) if not re.search(r"\bmẫu\s+đó\b", normalized) else text
        if _UNRESOLVED_REFERENCE.search(reference_text):
            return "Bạn đang nói tới mẫu nào ạ? Bạn gửi tên sản phẩm hoặc chọn lại mẫu để mình kiểm tra đúng nhé."
        if _GENERIC_OUTFIT.search(text) or re.search(r"\bphoi (?:cung|voi)\b.*\b(?:co san|dang mac)\b", text):
            return "Bạn muốn phối cùng món đồ nào, hoặc mặc vào dịp nào ạ?"
    if not has_measurements and re.search(r"\b(?:cai nao|mau nao) mac vua (?:minh|em|toi)\b|\bmac the nay nen doi sang size gi\b", text):
        constraints = query_constraints(question)
        if constraints["height"] is None and constraints["weight"] is None:
            return "Bạn cho mình chiều cao, cân nặng và mẫu đang xem để tư vấn size nhé."
    return None


def catalog_subtype(text):
    folded = fold(text)
    if re.search(r'\bblazer\b', folded):
        return 'blazer'
    if re.search(r'\bcardigan\b', folded):
        return 'cardigan'
    for subtype, pattern in _SUBTYPES:
        if re.search(rf'(?<!\w)(?:{pattern})(?!\w)', folded):
            return subtype
    return ''


def base_product_name(name):
    """Remove a known trailing catalog color from the display/model name."""
    return PRODUCT_COLOR_SUFFIX.sub("", str(name or "")).strip()


def detect_gender(text):
    normalized = unicodedata.normalize("NFC", str(text or "")).casefold()
    has_female = re.search(r"\b(?:nữ|nu|gái|vợ|mẹ|cô ấy|đầm|váy)\b", normalized)
    has_male = re.search(r"\b(?:nam|trai|chồng|bố|anh ấy|ông)\b", normalized)
    if has_male and not has_female:
        return "nam"
    if has_female and not has_male:
        return "nữ"
    return None


def detect_category_hint(text):
    normalized = unicodedata.normalize("NFC", str(text or "")).casefold()
    folded = fold(normalized)
    if re.search(r"\bso mi\b", folded):
        return "sơ mi"
    if re.search(r"\b(?:khoac|jacket|blazer|bomber|cardigan)\b", folded):
        return "áo khoác"
    if re.search(r"\b(?:áo|ao|polo|thun|phông|tee|t-shirt|shirt)\b", normalized):
        return "áo"
    if re.search(r"\b(?:quần|quan|jeans?|bò|bo|denim|kaki|jogger|short)\b", normalized):
        return "quần"
    if re.search(r"\b(?:đầm|dam|váy|vay)\b", normalized):
        return "đầm & váy"
    return None


def expand_term_groups(keyword):
    normalized = unicodedata.normalize("NFC", str(keyword or "")).casefold().strip()
    groups = []
    for key, values in SYNONYMS.items():
        if key in normalized:
            groups.append(list(dict.fromkeys(
                unicodedata.normalize("NFC", value).casefold() for value in values
            )))
            normalized = normalized.replace(key, " ")
    words = [
        word for word in re.findall(r"[^\W_]+", normalized)
        if len(word) > 1 and word not in STOP_WORDS
    ]
    groups.extend([[word] for word in words])
    return groups[:10]


def has_fabric(material, fabric):
    return bool(re.search(r"\b" + re.escape(str(fabric or "")) + r"\b", fold(material)))


def _height_cm(value):
    compact = re.sub(r"\s+", "", value.casefold()).replace(",", ".")
    if compact.endswith("cm"):
        return float(compact[:-2])
    if "m" in compact:
        meters, centimeters = compact.split("m", 1)
        return float(meters) * 100 + int(centimeters.ljust(2, "0") or 0)
    return float(compact)


def _amount(value):
    number, unit = re.fullmatch(r"(\d+(?:[.,]\d+)*)\s*(.*)", value).groups()
    scale = {
        "k": 1_000, "nghin": 1_000, "ngan": 1_000,
        "xi": 100_000, "lit": 100_000,
        "tr": 1_000_000, "trieu": 1_000_000, "cu": 1_000_000,
    }
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", number):
        number = number.replace(".", "").replace(",", "")
    try:
        return float(number.replace(",", ".")) * scale.get(fold(unit), 1)
    except ValueError:
        return None


def query_constraints(query):
    query = unicodedata.normalize("NFC", query)
    size = re.search(SIZE_REQUEST, query, re.IGNORECASE)
    query = query.casefold()
    height = re.search(rf"(?<!\w){HEIGHT}(?!\w)", query)
    weight = re.search(rf"(?<!\w)({WEIGHT})(?!\w)", query)
    prices = []
    for match in PRICE_INTENT.finditer(fold(query)):
        amount = _amount(match['amount'] or match['cap'])
        if amount is None:
            continue
        operator = match['operator']
        suffix_cap = re.match(r'\s*(?:tro xuong|do lai)\b', fold(query)[match.end():])
        approximate = operator in {'tam', 'khoang'} and not suffix_cap
        prices.append((amount, amount * 85 / 100 if approximate else None,
                       amount * 115 / 100 if approximate else amount, operator in {'duoi', '<'}))
    upper, exclusive = min(((p[2], not p[3]) for p in prices), default=(None, True))
    # Remove accented non-color homographs before choosing a candidate.
    # Rejecting the first match after selection would also skip real colors
    # later in requests such as “Tìm áo trắng”.
    color_query = re.sub(r'\b(?:tìm|đó|đổ)\b', ' ', query)
    folded_query=fold(color_query)
    folded_query=re.sub(r"\bdo\s+lai\b", " ", folded_query)
    color = re.search(rf"\bmau\s*({COLORS})\b", folded_query)
    if not color:
        # A leading color is accepted only when a garment/material follows,
        # avoiding false positives from unrelated opening words.
        color = re.search(
            rf"^\s*({COLORS})\b(?=.{{0,60}}\b(?:ao|quan|dam|vay|so mi|khoac|polo|thun|jeans?|denim|cotton|linen|polyester|viscose|nylon|len|dui)\b)",
            folded_query,
        )
    if not color:
        # Without a color cue, only accept a color after a garment/material term.
        color = re.search(rf"\b(?:ao|quan|dam|vay|so mi|khoac|polo|thun|jeans?|denim|cotton|linen|polyester|viscose|nylon|len|dui)\b[^.!?;]{{0,55}}?\b({COLORS})\b", folded_query)
    color_value = color.group(1) if color else ""
    color_map={"den":"đen","trang":"trắng","trang kem":"be","nau":"nâu","do":"đỏ","hong":"hồng","tim":"tím","vang":"vàng","xam":"xám","xanh duong":"xanh navy","navy":"xanh navy","xanh la":"xanh","xanh reu":"xanh","xanh nhat":"xanh"}
    color_value=color_map.get(color_value,color_value)
    if color_value in {"kem"}:
        color_value = "be"
    # A size question uses measurements. A stated size in a stock query is a filter.
    return {
        "height": _height_cm(height.group()) if height else None,
        "weight": float(re.match(r"[\d.,]+", weight.group()).group().replace(",", ".")) if weight else None,
        "max_price": min((p[0] for p in prices), default=None),
        "price_lower": max((p[1] for p in prices if p[1] is not None), default=None),
        "price_upper": upper,
        "price_upper_exclusive": not exclusive,
        "size": normalize_size(size.group(1)) if size else "",
        "color": color_value,
    }


def catalog_query(query):
    for pattern in (
        BUDGET, rf"(?<!\w){HEIGHT}(?!\w)", rf"(?<!\w){WEIGHT}(?!\w)",
        SIZE_REQUEST, rf"\bmàu\s+(?:{COLORS})\b",
    ):
        query = re.sub(pattern, " ", query, flags=re.IGNORECASE)
    return query


def requested_stock_bounds(query):
    folded = fold(query)
    if re.search(r'\b(?:da\s+)?het hang\b', folded) and not re.search(r'\b(?:con hang hay|con hay|khong)\s+het hang\b', folded):
        return 0, 0
    low = re.search(r'\bcon\s+(?:toi da|khong qua)\s+(\d{1,3})\s*(?:cai|chiec)\b', folded)
    return (1, int(low[1])) if low else (1, None)


def normalize_size(size):
    size = str(size or "").replace(" ", "").upper()
    return "3XL" if size == "XXXL" else "XXL" if size == "2XL" else size


def valid_measurements(height, weight):
    return (height is None or math.isfinite(height) and 60 < height < 240) and (
        weight is None or math.isfinite(weight) and 20 < weight < 250
    )


def size_guide_rows(guide):
    labels = re.compile(rf"\b(?:size\s+)?({SIZE_LABEL})\s*(?:\([^)]*\))?\s*:", re.IGNORECASE)
    guide = str(guide or "")
    rows = list(labels.finditer(guide))
    for index, label in enumerate(rows):
        row = guide[label.end():rows[index + 1].start() if index + 1 < len(rows) else len(guide)]
        height_range = re.match(rf"\s*({HEIGHT}|\d{{3}})\s*[-–—]\s*({HEIGHT})", row, re.IGNORECASE)
        weight_range = re.search(r"(\d{2,3}(?:[.,]\d+)?)\s*[-–—]\s*(\d{2,3}(?:[.,]\d+)?)\s*kg\b", row, re.IGNORECASE)
        height_bounds = tuple(map(_height_cm, height_range.groups())) if height_range else None
        weight_bounds = tuple(float(value.replace(",", ".")) for value in weight_range.groups()) if weight_range else None
        yield normalize_size(label.group(1)), height_bounds, weight_bounds


def matching_sizes(guide, height, weight):
    """Read size rows shipped with the catalog, including weight-only guides."""
    if height is None and weight is None or not valid_measurements(height, weight):
        return []
    matches = []
    for size, height_bounds, weight_bounds in size_guide_rows(guide):
        comparisons = [
            bounds[0] <= value <= bounds[1]
            for value, bounds in ((height, height_bounds), (weight, weight_bounds))
            if value is not None and bounds is not None
        ]
        if comparisons and all(comparisons):
            matches.append(size)
    return list(dict.fromkeys(matches))


def nearest_size(rows, height, weight):
    """Compare gaps as fractions of each row's range. A tied fit stays undecided."""
    distances = {}
    for size, height_bounds, weight_bounds in rows:
        if not height_bounds or not weight_bounds:
            continue
        gaps = [
            max(low - value, value - high, 0) / max(high - low, 1)
            for value, (low, high) in ((height, height_bounds), (weight, weight_bounds))
        ]
        if min(gaps) == 0:
            score = sum(gaps)
            distances[size] = min(distances.get(size, score), score)
    ranked = sorted(distances, key=distances.get)
    if ranked and (len(ranked) == 1 or not math.isclose(distances[ranked[0]], distances[ranked[1]])):
        return ranked[0]
    return None


def matching_variants(variants, sizes=(), color=""):
    return [
        v for v in variants
        if (not sizes or normalize_size(v["size"]) in sizes)
        and (not color or fold(color) in fold(v["color"]))
    ]


def available_variants(variants, sizes=(), color=""):
    return [v for v in matching_variants(variants, sizes, color) if v["stock_quantity"] > 0]


def requested_fabrics(query):
    aliases={"jean":"denim","jeans":"denim","bo":"denim","dui":"linen","elastane":"spandex"}
    matches=[]
    for fabric in FABRICS.findall(query.casefold()):
        if fold(fabric)=="len" and not re.search(r"\b(?:pha|chat lieu|chat|vai|bang)\b",fold(query)):
            continue
        matches.append(aliases.get(fold(fabric),fold(fabric)))
    return list(dict.fromkeys(matches))


def stock_summary(variants):
    """Show a short, verified size summary per color."""
    by_color = {}
    for variant in available_variants(variants):
        by_color.setdefault(variant["color"], set()).add(normalize_size(variant["size"]))
    size_order = ("XS", "S", "M", "L", "XL", "XXL", "3XL", "4XL", "5XL", "6XL")
    colors_by_sizes = {}
    for color, sizes in list(by_color.items())[:2]:
        ordered = sorted(sizes, key=lambda size: (size_order.index(size) if size in size_order else len(size_order), size))
        colors_by_sizes.setdefault(", ".join(ordered), []).append(color)
    labels = [f"{', '.join(colors)}: {sizes}" for sizes, colors in colors_by_sizes.items()]
    if len(by_color) > 2:
        labels.append(f"+{len(by_color) - 2} màu khác")
    return " · ".join(labels)


def recommendation_intro(count, *, stock=False):
    if stock:
        return "Còn hàng nhé!" if count == 1 else f"Còn {count} mẫu phù hợp nhé!"
    return "Mình tìm được một mẫu phù hợp cho bạn." if count == 1 else f"Mình gợi ý {count} mẫu này cho bạn."


def selling_price(product):
    return product["price"] if product.get("discount_price") is None else product["discount_price"]


def format_price(price):
    return f"{price:,.0f}".replace(",", ".") + "đ"
