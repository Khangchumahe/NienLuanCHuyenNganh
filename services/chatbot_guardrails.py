"""Request-level privacy, budget and short-lived cache helpers for the chatbot."""
import hashlib
import os
import re
import threading
import time
import unicodedata

from database.db import get_db_connection

_cache = {}
_cache_lock = threading.RLock()
_SECRET_PATTERNS = (
    (re.compile(r"(?i)([?&]key=)[^&\s]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/-]+=*"), r"\1[REDACTED]"),
    (re.compile(r"AIza[0-9A-Za-z_-]{20,}"), "[REDACTED_KEY]"),
)
_PERSONAL_PATTERNS = (
    re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
    re.compile(r"(?<!\d)(?:\+?84|0)(?:[ .-]?\d){8,10}(?!\d)"),
    re.compile(r"(?i)\b(?:địa chỉ|address)\s*[:=]\s*[^,;.!?\n]{4,}"),
)
_ORDER_CODE = re.compile(r"\bORD-[A-Z0-9-]+\b", re.IGNORECASE)


def sanitize_secret(value):
    text = str(value)
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def redact_personal_data(value):
    text = str(value)
    for pattern in _PERSONAL_PATTERNS:
        text = pattern.sub("[đã ẩn thông tin liên hệ]", text)
    return text[:500]


def redact_unowned_order_codes(value, customer_user_id):
    """Remove order identifiers unless the signed-in customer owns the order."""
    text = str(value or "")
    codes = list(dict.fromkeys(_ORDER_CODE.findall(text)))
    if not codes:
        return text
    from database.db import get_db_connection
    conn = get_db_connection()
    try:
        for code in codes:
            row = conn.execute(
                "SELECT 1 FROM customer_order_links l JOIN orders o ON o.id=l.order_id "
                "WHERE o.order_code=? COLLATE NOCASE AND l.user_id=?",
                (code, customer_user_id),
            ).fetchone() if customer_user_id is not None else None
            if row is None:
                text = re.sub(re.escape(code), "[mã đơn đã ẩn]", text, flags=re.IGNORECASE)
        return text
    finally:
        conn.close()


def _limits():
    def number(name, default):
        try:
            return max(0, int(os.environ.get(name, default)))
        except (TypeError, ValueError):
            return default
    return (number("CHATBOT_DAILY_CALL_LIMIT", 1000),
            number("CHATBOT_USER_DAILY_LIMIT", 30),
            number("CHATBOT_ANON_DAILY_LIMIT", 5))


def reserve_request(identity_type, identity, input_tokens=0, output_tokens=0, call_count=2):
    """Atomically reserve model calls; agentic flow makes one analysis + one answer call."""
    limits = _limits()
    if any(limit == 0 for limit in limits):
        return False
    digest = hashlib.sha256(str(identity).encode("utf-8")).hexdigest()
    day = time.strftime("%Y-%m-%d", time.gmtime())
    conn = get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT COALESCE(SUM(calls),0) FROM llm_usage WHERE usage_date=?", (day,)).fetchone()
        system_calls = row[0]
        row = conn.execute("SELECT calls FROM llm_usage WHERE usage_date=? AND identity_type=? AND identity_hash=?",
                           (day, identity_type, digest)).fetchone()
        identity_calls = row[0] if row else 0
        identity_limit = limits[1] if identity_type == "user" else limits[2]
        call_count = max(1, int(call_count))
        if system_calls + call_count > limits[0] or identity_calls + call_count > identity_limit:
            conn.rollback()
            return False
        conn.execute("""INSERT INTO llm_usage
            (usage_date,identity_type,identity_hash,calls,input_tokens_est,output_tokens_est,status)
            VALUES(?,?,?, ?,?,?, 'reserved') ON CONFLICT(usage_date,identity_type,identity_hash)
            DO UPDATE SET calls=calls+excluded.calls,input_tokens_est=input_tokens_est+excluded.input_tokens_est,
            output_tokens_est=output_tokens_est+excluded.output_tokens_est,status='reserved'""",
                     (day, identity_type, digest, call_count, int(input_tokens), int(output_tokens)))
        conn.commit()
        return True
    finally:
        conn.close()


def record_outcome(identity_type, identity, outcome):
    """Store non-PII daily request outcome counters in the same aggregated ledger."""
    if identity_type not in ('user','ip_hash'):
        return
    digest=hashlib.sha256(str(identity).encode('utf-8')).hexdigest()
    day=time.strftime('%Y-%m-%d',time.gmtime())
    columns={'llm':('llm_requests',),'rules':('rules_responses',),'degraded':('degraded_responses',),
             'cache':('cache_hits',),'error':('errors','degraded_responses'),
             'circuit_open':('circuit_open_count','degraded_responses')}.get(outcome)
    if not columns: return
    updates=','.join(f'{name}={name}+1' for name in columns)
    conn=get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute(f'''INSERT INTO llm_usage (usage_date,identity_type,identity_hash,logical_requests,{','.join(columns)},status)
            VALUES(?,?,?,1,{','.join('1' for _ in columns)},?) ON CONFLICT(usage_date,identity_type,identity_hash)
            DO UPDATE SET logical_requests=logical_requests+1,{updates},status=excluded.status''',
            (day,identity_type,digest,outcome))
        conn.commit()
    finally: conn.close()


def catalog_cache_version():
    conn = get_db_connection()
    try:
        rows = conn.execute("SELECT p.id,p.name,p.price,p.discount_price,p.is_published,v.id,v.sku,v.color,v.size,v.stock_quantity "
                            "FROM products p LEFT JOIN product_variants v ON v.product_id=p.id ORDER BY p.id,v.id").fetchall()
        material = "\n".join("|".join("" if value is None else str(value) for value in tuple(row)) for row in rows)
        return hashlib.sha256(material.encode("utf-8")).hexdigest()
    finally:
        conn.close()


def cache_key(question, version):
    folded = unicodedata.normalize("NFD", str(question).casefold())
    normalized = " ".join("".join(c for c in folded if not unicodedata.combining(c)).replace("đ", "d").split())
    return hashlib.sha256((version + "\0" + normalized).encode("utf-8")).hexdigest()


def get_cached(question, version, ttl=120):
    key = cache_key(question, version)
    with _cache_lock:
        value = _cache.get(key)
        if not value or value[0] < time.monotonic():
            _cache.pop(key, None)
            return None
        return value[1]


def put_cached(question, version, result, ttl=120):
    key = cache_key(question, version)
    with _cache_lock:
        _cache[key] = (time.monotonic() + ttl, result)


def clear_cache():
    with _cache_lock:
        _cache.clear()


class SecretRedactionFilter:
    """Logging filter that masks secrets even when an SDK embeds them in exception text."""
    def filter(self, record):
        try:
            record.msg = sanitize_secret(record.getMessage())
            record.args = ()
        except Exception:
            record.msg = '[log message redacted]'
            record.args = ()
        return True


def install_log_filter():
    import logging
    root = logging.getLogger()
    if not any(isinstance(item, SecretRedactionFilter) for item in root.filters):
        root.addFilter(SecretRedactionFilter())
    for handler in root.handlers:
        if not any(isinstance(item, SecretRedactionFilter) for item in handler.filters):
            handler.addFilter(SecretRedactionFilter())
