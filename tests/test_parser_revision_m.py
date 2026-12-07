import pytest

from services.rag_rules import STOCK_QUESTION, catalog_query, query_constraints


@pytest.mark.parametrize(("question", "expected"), [
    ("Shop kiếm giúp em cardigan sz M để mặc đi học", "M"),
    ("Mình muốn thử polo tay dài sz XL cuối tuần này", "XL"),
    ("Để mình xem mẫu váy xếp ly sz S nha", "S"),
    ("Bạn cho xem áo khoác khóa kéo sz.L với", "L"),
    ("Có quần tây ống đứng szM cho mình thử không?", "M"),
])
def test_size_abbreviation_extracted_and_removed_from_catalog_text(question, expected):
    assert query_constraints(question)["size"] == expected
    assert "sz" not in catalog_query(question)


@pytest.mark.parametrize("question", [
    "Mình muốn xem mẫu mã TSZM9",
    "Mã tem đang ghi AURA-SZ-M01",
    "Shop có đổi được mã AURA-szM không?",
    "Chỗ hướng dẫn in sz.L.example để ghi chú",
    "Mình từng thấy chữ szm trong mã sản phẩm này",
    "Đo áo khoảng 1m60 rồi tư vấn giúp mình",
    "Gửi mình blouse sz XLARGE mới về",
])
def test_size_abbreviation_does_not_capture_codes_or_partial_sizes(question):
    assert query_constraints(question)["size"] == ""


def test_stock_cue_recognizes_abbreviated_size():
    assert STOCK_QUESTION.search("Mẫu đầm nơ vai còn sz.L không shop?")


@pytest.mark.parametrize(("question", "expected"), [
    ("Chọn giúp mình áo khoác ko qua 650 ngan nha", 650_000),
    ("Có mẫu chân váy dài ko qua 4 xi không shop?", 400_000),
    ("Mình đặt trần quần ống suông ko qua 5 xị thôi", 500_000),
    ("Tìm mẫu polo trơn ko qua 3 lit giúp em", 300_000),
    ("Chọn mẫu thun cổ vuông ko qua 3 lít cho mình nhé", 300_000),
    ("Em muốn xem cardigan dáng dài ko qua 1 cu", 1_000_000),
    ("Cho xem bộ phối sẵn ko qua 1,5 củ nha", 1_500_000),
])
def test_informal_budget_is_an_inclusive_cap(question, expected):
    rules = query_constraints(question)
    assert rules["max_price"] == rules["price_upper"] == expected
    assert rules["price_lower"] is None
    assert rules["price_upper_exclusive"] is False
    assert "ko qua" not in catalog_query(question)


@pytest.mark.parametrize(("question", "expected"), [
    ("Áo dài dưới 8 xị để dự tiệc", (800_000, None, 800_000, True)),
    ("tìm gile len tầm 2,5 lit thôi", (250_000, 212_500, 287_500, False)),
    ("Đầm midi 1 cu đổ lại có mẫu nào?", (1_000_000, None, 1_000_000, False)),
])
def test_currency_units_preserve_existing_budget_operator_semantics(question, expected):
    rules = query_constraints(question)
    assert tuple(rules[key] for key in (
        "max_price", "price_lower", "price_upper", "price_upper_exclusive",
    )) == expected


@pytest.mark.parametrize("question", [
    "Mình mang theo bình 2 lít nước",
    "Mẫu này còn 4 xi trong ghi chú mã tem",
    "Ko qua cửa chính thì tìm áo xoắn được không?",
])
def test_currency_units_outside_budget_expression_do_not_set_a_cap(question):
    assert query_constraints(question)["max_price"] is None
