"""
RAG (Retrieval-Augmented Generation) Engine cho Cửa Hàng Thời Trang
Cơ chế hoạt động 4 bước chuẩn Kỹ thuật phần mềm:
1. Ingestion / Knowledge Base: Lập chỉ mục tài liệu sản phẩm từ CSDL SQL.
2. Retrieval: Phân tích vector / Cosine Similarity để tìm Top-K sản phẩm khớp với nhu cầu (size, cân nặng, phong cách, giá).
3. Augmentation: Đóng gói tài liệu trích xuất vào Prompt bối cảnh.
4. Generation: Sinh câu trả lời tư vấn thời trang và trả về Trace log phục vụ kiểm tra/bảo vệ đồ án.
"""

from collections import Counter
import math
import re
from threading import RLock
import unicodedata
from database.db import get_all_products, get_published_rag_catalog
from services.catalog_vectors import semantic_scores
from services.rag_rules import (
    HEIGHT, STOP_WORDS, STOCK_QUESTION, WEIGHT, base_product_name, catalog_query, detect_category_hint,
    detect_gender, expand_term_groups, fold, matching_sizes, matching_variants,
    normalize_size, query_constraints, recommendation_intro, requested_fabrics, selling_price,
    stock_summary, valid_measurements,
)


def _synchronized(method):
    def wrapped(self, *args, **kwargs):
        with self._data_lock:
            return method(self, *args, **kwargs)
    return wrapped


MIN_COSINE_MATCH_SCORE = 0.15
MIN_COSINE_CLARIFY_SCORE = 0.1

class RAGEngine:
    def __init__(self):
        self._data_lock = RLock()
        self.knowledge_base = []
        self.idf = {}
        self._source_signature = None
        self.sync_knowledge_base()

    @staticmethod
    def _catalog_signature(products):
        return tuple(sorted((
            product['id'], product['name'], product['category_name'],
            product.get('material') or '', product.get('style') or '',
            product.get('description') or '',
        ) for product in products))

    def _rebuild_from_products(self, products):
        chunks = []
        for product in products:
            weights = Counter()
            # Only relatively stable catalog text belongs in the lexical index.
            for field, weight in ((product['name'], 3), (product['category_name'], 2),
                                  (product.get('material'), 1.5), (product.get('style'), 1.5),
                                  (product.get('description'), 1)):
                for token in self._tokenize(field):
                    weights[token] += weight
            chunks.append({
                'product_id': product['id'], 'product_name': product['name'],
                'category': product['category_name'], 'material': product.get('material') or '',
                'style': product.get('style') or '', 'description': product.get('description') or '',
                'tokens': weights,
            })
        frequency = Counter(token for chunk in chunks for token in chunk['tokens'])
        self.idf = {token: 1 + math.log((len(chunks) + 1) / (count + 1)) for token, count in frequency.items()}
        self.knowledge_base = chunks
        self._source_signature = self._catalog_signature(products)

    @_synchronized
    def _refresh_if_catalog_changed(self):
        products = get_published_rag_catalog()
        signature = self._catalog_signature(products)
        if signature != self._source_signature:
            self._rebuild_from_products(products)
            return True
        return False

    @_synchronized
    def sync_knowledge_base(self):
        """
        Bước 1: Ingestion & Chunking
        Đồng bộ dữ liệu sản phẩm mới nhất từ CSDL SQL vào bộ nhớ Knowledge Base của RAG.
        """
        products = get_published_rag_catalog()
        self._rebuild_from_products(products)
        return len(self.knowledge_base)

    @staticmethod
    def _load_live_products(product_ids):
        """Load volatile facts only after lexical candidate retrieval."""
        wanted = set(product_ids)
        return {
            product['id']: product for product in get_all_products()
            if product['id'] in wanted
        }

    @staticmethod
    def _tokenize(text):
        """Tách từ ngữ tiếng Việt chuẩn hóa NFC và lọc bỏ Stop Words"""
        normalized = unicodedata.normalize("NFC", str(text or "")).casefold()
        token_pattern = rf"(?<!\w)(?:{HEIGHT}|{WEIGHT}|size\s+[0-9a-z]+)(?!\w)|[^\W_]+"
        return [
            fold(token) for token in re.findall(token_pattern, normalized)
            if len(token) > 1 and token not in STOP_WORDS
        ]

    @_synchronized
    def _compute_cosine_similarity(self, query_tokens, doc_tokens):
        query = Counter(query_tokens)
        document = Counter(doc_tokens)
        if not query or not document:
            return 0.0
        unseen = 1 + math.log(len(self.knowledge_base) + 1)
        query_vector = {word: count * self.idf.get(word, unseen) for word, count in query.items()}
        doc_vector = {word: count * self.idf.get(word, 1) for word, count in document.items()}
        dot = sum(weight * doc_vector.get(word, 0) for word, weight in query_vector.items())
        length = math.hypot(*query_vector.values()) * math.hypot(*doc_vector.values())
        return round(dot / length, 4)

    @_synchronized
    def retrieve(self, query, top_k=3, *, in_stock_only=True):
        self._refresh_if_catalog_changed()
        constraints = query_constraints(query)
        clean_query = catalog_query(query)
        query_tokens = self._tokenize(clean_query)
        groups = expand_term_groups(clean_query)
        gender = detect_gender(clean_query)
        category_hint = detect_category_hint(clean_query)
        fabrics = requested_fabrics(clean_query)
        height, weight = constraints["height"], constraints["weight"]
        has_measurements = height is not None or weight is not None
        if not valid_measurements(height, weight):
            return []

        named = self.named_products(query)
        scored = []
        semantic = semantic_scores(clean_query, [doc['product_id'] for doc in self.knowledge_base])
        for doc in self.knowledge_base:
            if named and doc["product_name"] not in named:
                continue
            material = fold(doc["material"])
            if any(not re.search(r"\b" + re.escape(fabric) + r"\b", material) for fabric in fabrics):
                continue
            category = fold(doc["category"])
            name = fold(doc["product_name"])
            if (gender == "nam" and "nu" in category) or (gender == "nữ" and "nam" in category):
                continue
            if category_hint == "sơ mi" and "so mi" not in name:
                continue
            if category_hint == "áo khoác" and "khoac" not in category and not re.search(r"\b(khoac|blazer|bomber|cardigan)\b", name):
                continue
            if category_hint in ("áo", "quần", "đầm & váy"):
                prefixes = {"áo": ("ao",), "quần": ("quan",), "đầm & váy": ("dam", "vay")}
                if not category.startswith(prefixes[category_hint]):
                    continue
            matched_tokens = list(query_tokens)
            for group in groups:
                if len(group) < 2:
                    continue
                alternatives = [self._tokenize(alias) for alias in group]
                best = max(alternatives, key=lambda words: sum(word in doc["tokens"] for word in words))
                if best and any(word in doc["tokens"] for word in best):
                    original = self._tokenize(group[0])
                    matched_tokens = [word for word in matched_tokens if word not in original] + best
            similarity = self._compute_cosine_similarity(matched_tokens, doc["tokens"])
            vector_score = semantic.get(doc['product_id'], 0)
            if vector_score >= 0.50:
                similarity = max(similarity, round(0.6 * similarity + 0.4 * vector_score, 4))
            if similarity >= MIN_COSINE_CLARIFY_SCORE:
                scored.append({
                    **doc, "similarity_score": similarity, "rank_score": similarity,
                })

        # Retrieval has identified lexical candidates. Read price, inventory,
        # color, size guide, image and publication state from SQLite now.
        live_products = self._load_live_products([doc['product_id'] for doc in scored])
        filtered = []
        for doc in scored:
            live = live_products.get(doc['product_id'])
            if live is None:  # deleted or hidden after the text-index lookup
                continue
            price = selling_price(live)
            upper = constraints['price_upper']
            lower = constraints['price_lower']
            if upper is not None and (price > upper or (price == upper and constraints['price_upper_exclusive'])):
                continue
            if lower is not None and price < lower:
                continue
            sizes = [constraints['size']] if constraints['size'] else []
            if has_measurements:
                fits = matching_sizes(live.get('size_guide'), height, weight)
                sizes = [size for size in fits if not sizes or size in sizes]
                if not sizes:
                    continue
            variants = matching_variants(live['variants'], sizes, constraints['color'])
            if in_stock_only:
                variants = [variant for variant in variants if variant['stock_quantity'] > 0]
            if not variants:
                continue
            doc.update({
                'price': price, 'image_url': live.get('image_url'),
                'size_guide': live.get('size_guide'), 'variants': variants,
                'fit_sizes': list(dict.fromkeys(normalize_size(v['size']) for v in variants)) if has_measurements else [],
                'rank_score': doc['similarity_score'] + (0.05 if has_measurements else 0) + min(len(variants), 5) * 0.005,
            })
            filtered.append(doc)
        scored = filtered

        scored.sort(key=lambda doc: doc["rank_score"], reverse=True)
        qualified = [doc for doc in scored if doc["similarity_score"] >= MIN_COSINE_MATCH_SCORE]
        candidates = qualified or scored

        # The demo catalog stores each color as a separate product row. Group
        # those rows by the model name before selecting Top-K so colors do not
        # crowd out distinct models.
        grouped = {}
        for doc in candidates:
            base_name = base_product_name(doc["product_name"])
            key = fold(base_name)
            if key not in grouped:
                grouped[key] = {
                    **doc,
                    "product_name": base_name,
                    "product_ids": [doc["product_id"]],
                    "variants": list(doc["variants"]),
                    "available_colors": [],
                }
                continue
            group = grouped[key]
            group["product_ids"].append(doc["product_id"])
            existing_variants = {variant["id"] for variant in group["variants"]}
            group["variants"].extend(
                variant for variant in doc["variants"]
                if variant["id"] not in existing_variants
            )
            if doc["rank_score"] > group["rank_score"]:
                group.update({
                    "product_id": doc["product_id"],
                    "image_url": doc["image_url"],
                    "similarity_score": doc["similarity_score"],
                    "rank_score": doc["rank_score"],
                })

        results = list(grouped.values())
        for group in results:
            group["product_ids"] = list(dict.fromkeys(group["product_ids"]))
            group["available_colors"] = list(dict.fromkeys(
                variant["color"] for variant in group["variants"]
                if variant["stock_quantity"] > 0
            ))
            group["fit_sizes"] = list(dict.fromkeys(
                normalize_size(variant["size"])
                for variant in group["variants"]
            )) if has_measurements else []
            inventory_parts = []
            for color in group["available_colors"]:
                sizes = dict.fromkeys(
                    item["size"] for item in group["variants"]
                    if item["color"] == color and item["stock_quantity"] > 0
                )
                for size in sizes:
                    quantity = sum(
                        item["stock_quantity"] for item in group["variants"]
                        if item["color"] == color and item["size"] == size
                    )
                    inventory_parts.append(
                        f"{color} (Size {size}: còn {quantity} cái)"
                    )
            color_inventory = ", ".join(inventory_parts)
            group["content"] = (
                f"Sản phẩm: {group['product_name']}.\n"
                f"Danh mục: {group['category']}.\n"
                f"Giá bán: {group['price']:,.0f} VNĐ.\n"
                f"Chất liệu: {group['material']}.\n"
                f"Phong cách: {group['style']}.\n"
                f"Bảng size: {group['size_guide']}.\n"
                f"Màu và tồn kho: {color_inventory}."
            )
        results.sort(key=lambda doc: doc["rank_score"], reverse=True)
        return results[:top_k]

    @_synchronized
    def named_products(self, query):
        normalized = fold(query)
        names = [
            doc["product_name"] for doc in self.knowledge_base
            if re.search(r"(?<!\w)" + re.escape(fold(doc["product_name"])) + r"(?!\w)", normalized)
        ]
        # Prefer the full title when another product has a name that is part of it.
        return {name for name in names if not any(name != other and fold(name) in fold(other) for other in names)}

    def build_augmented_prompt(self, query, retrieved_chunks):
        """
        Bước 3: Augmentation (Ghép Context vào Prompt)
        """
        context_text = "\n---\n".join([f"[Tài liệu {i+1}]:\n{c['content']}" for i, c in enumerate(retrieved_chunks)])
        
        system_prompt = (
            "BẠN LÀ TRỢ LÝ TƯ VẤN THỜI TRANG AI THÔNG MINH CỦA CỬA HÀNG.\n"
            "Nhiệm vụ của bạn là: Tư vấn kích thước (size) chuẩn xác dựa vào chiều cao và cân nặng của khách, "
            "gợi ý phong cách phối đồ phù hợp và cung cấp thông tin sản phẩm dựa ĐÚNG vào các tài liệu trong kho.\n\n"
            "QUY TẮC:\n"
            "1. Chỉ gợi ý những sản phẩm và thông tin có trong phần 'DỮ LIỆU SẢN PHẨM TRÍCH XUẤT (RETRIEVED CONTEXT)'.\n"
            "2. Luôn nói rõ lý do chọn size (ví dụ: 'Với chiều cao 1m70, nặng 64kg, quý khách vừa vặn nhất với Size M...').\n"
            "3. Giọng điệu thân thiện, chu đáo, chuyên nghiệp."
        )
        
        full_prompt = (
            f"{system_prompt}\n\n"
            f"=== DỮ LIỆU SẢN PHẨM TRÍCH XUẤT TỪ CSDL (RETRIEVED CONTEXT) ===\n"
            f"{context_text if context_text else 'Không tìm thấy sản phẩm nào khớp chính xác trong kho.'}\n\n"
            f"=== CÂU HỎI CỦA KHÁCH HÀNG ===\n"
            f"{query}\n\n"
            f"=== CÂU TRẢ LỜI CỦA BẠN ==="
        )
        return full_prompt

    @_synchronized
    def has_mixed_gender_matches(self, query):
        possible = self.retrieve(query, top_k=len(self.knowledge_base))
        genders = {
            "nam" if "nam" in fold(item["category"])
            else "nữ" if "nu" in fold(item["category"])
            else "unisex"
            for item in possible
        }
        return {"nam", "nữ"} <= genders

    @_synchronized
    def generate_response(self, query):
        """
        Bước 4: Generation & Tạo RAG Trace (Minh chứng trực quan luồng RAG)
        """
        constraints = query_constraints(query)
        if (
            (constraints["height"] is not None or constraints["weight"] is not None)
            and not detect_gender(query)
            and self.has_mixed_gender_matches(query)
        ):
            return {
                "answer": "Bạn mua cho nam hay nữ ạ?",
                "recommended_products": [],
                "rag_trace": {
                    "generation_mode": "template",
                    "query": query,
                    "query_tokens": self._tokenize(query),
                    "retrieved_count": 0,
                    "retrieved_chunks": [],
                    "augmented_prompt": self.build_augmented_prompt(query, []),
                    "outcome": "CLARIFY",
                },
            }

        # Trích xuất sản phẩm liên quan
        retrieved_chunks = self.retrieve(query, top_k=3)
        augmented_prompt = self.build_augmented_prompt(query, retrieved_chunks)
        
        # Nếu không có tài liệu nào đủ tương đồng
        if not retrieved_chunks:
            candidates = self.retrieve(query, in_stock_only=False)
            sold_out = bool(candidates) and all(
                item["similarity_score"] >= MIN_COSINE_MATCH_SCORE
                and all(variant["stock_quantity"] <= 0 for variant in item["variants"])
                for item in candidates
            )
            if sold_out:
                answer = "Dạ, các mẫu hoặc biến thể khớp yêu cầu của bạn hiện đã hết hàng."
            else:
                answer = "Dạ, cửa hàng chưa tìm thấy mẫu quần áo khớp với yêu cầu của bạn."
            return {
                'answer': answer,
                'recommended_products': [],
                'rag_trace': {
                    'generation_mode': 'template',
                    'query': query,
                    'query_tokens': self._tokenize(query),
                    'retrieved_count': 0,
                    'retrieved_chunks': [],
                    'augmented_prompt': augmented_prompt,
                    'outcome': 'OUT_OF_STOCK' if sold_out else 'NO_MATCH',
                }
            }

        if retrieved_chunks[0]['similarity_score'] < MIN_COSINE_MATCH_SCORE:
            return {
                'answer': (
                    "Mình chưa đủ chắc để gợi ý sản phẩm phù hợp. "
                    "Bạn cho mình biết rõ hơn loại trang phục hoặc dịp sử dụng nhé?"
                ),
                'recommended_products': [],
                'rag_trace': {
                    'generation_mode': 'template',
                    'query': query,
                    'query_tokens': self._tokenize(query),
                    'retrieved_count': 0,
                    'retrieved_chunks': [],
                    'augmented_prompt': augmented_prompt,
                    'outcome': 'CLARIFY',
                }
            }

        qualified_chunks = [
            c for c in retrieved_chunks
            if c['similarity_score'] >= MIN_COSINE_MATCH_SCORE
        ]
        stock_question = bool(STOCK_QUESTION.search(query))
        answer = recommendation_intro(len(qualified_chunks), stock=stock_question)
        recommended_products = [
            {
                'id': c['product_id'],
                'name': c['product_name'],
                'price': c['price'],
                'image_url': c['image_url'],
                'material': c['material'],
                'fit_sizes': c.get('fit_sizes', []),
                'available_colors': c.get('available_colors', []),
                'stock_summary': stock_summary(c['variants']) if stock_question else '',
                'similarity_score': c['similarity_score']
            }
            for c in qualified_chunks
        ]

        return {
            'answer': answer,
            'recommended_products': recommended_products,
            'rag_trace': {
                'generation_mode': 'template',
                'query': query,
                'outcome': 'OK',
                'query_tokens': self._tokenize(query),
                'retrieved_count': len(qualified_chunks),
                'retrieved_chunks': [
                    {
                        'product_name': c['product_name'],
                        'similarity_score': c['similarity_score'],
                        'snippet': c['content'][:180] + "..."
                    }
                    for c in qualified_chunks
                ],
                'augmented_prompt': augmented_prompt
            }
        }

# Khởi tạo singleton RAG instance
rag_service = RAGEngine()
