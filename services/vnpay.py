"""VNPay Sandbox PAY 2.1.0 and QueryDR signing."""
from datetime import datetime, timedelta, timezone
import hmac
from ipaddress import ip_address
import re
import secrets
from urllib.parse import urlencode

HOST = "sandbox.vnpayment.vn"
PAY_PATH = "/paymentv2/vpcpay.html"
PAY_URL = f"https://{HOST}{PAY_PATH}"
QUERY_URL = f"https://{HOST}/merchant_webapi/api/transaction"
RETURN_PATH = "/payment/gateway/return/vnpay"
IPN_PATH = "/payment/gateway/ipn/vnpay"
VN_TZ = timezone(timedelta(hours=7))
TIMESTAMP = "%Y%m%d%H%M%S"
PAY_WINDOW = timedelta(minutes=15)
HASH_FIELDS = {"vnp_SecureHash", "vnp_SecureHashType"}
QUERY_REQUEST_FIELDS = (
    "vnp_RequestId", "vnp_Version", "vnp_Command", "vnp_TmnCode", "vnp_TxnRef",
    "vnp_TransactionDate", "vnp_CreateDate", "vnp_IpAddr", "vnp_OrderInfo",
)
QUERY_RESPONSE_FIELDS = (
    "vnp_ResponseId", "vnp_Command", "vnp_ResponseCode", "vnp_Message", "vnp_TmnCode",
    "vnp_TxnRef", "vnp_Amount", "vnp_BankCode", "vnp_PayDate", "vnp_TransactionNo",
    "vnp_TransactionType", "vnp_TransactionStatus", "vnp_OrderInfo",
)
PROMOTION_FIELDS = ("vnp_PromotionCode", "vnp_PromotionAmount")


def now():
    return datetime.now(VN_TZ)


def digest(secret, message):
    return hmac.digest(secret.encode(), message.encode(), "sha512").hex()


def query_string(params):
    items = sorted((key, value) for key, value in params.items()
                   if key.startswith("vnp_") and key not in HASH_FIELDS)
    return urlencode(items).replace("~", "%7E")


def matches(signature, expected):
    return (isinstance(signature, str) and re.fullmatch(r"[0-9a-fA-F]{128}", signature)
            and hmac.compare_digest(signature.lower(), expected))


def verify_pay(params, secret):
    return matches(params.get("vnp_SecureHash"), digest(secret, query_string(params)))


def payment_url(cfg, reference, amount, created, client_ip):
    params = {
        "vnp_Version": "2.1.0", "vnp_Command": "pay", "vnp_TmnCode": cfg["merchant"],
        "vnp_TxnRef": reference, "vnp_Amount": amount * 100, "vnp_CurrCode": "VND",
        "vnp_Locale": "vn", "vnp_OrderType": "other", "vnp_OrderInfo": f"Thanh toan {reference}",
        "vnp_IpAddr": normalized_ip(client_ip), "vnp_ReturnUrl": cfg["callback"] + RETURN_PATH,
        "vnp_CreateDate": created.strftime(TIMESTAMP),
        "vnp_ExpireDate": (created + PAY_WINDOW).strftime(TIMESTAMP),
    }
    message = query_string(params)
    return f"{PAY_URL}?{message}&vnp_SecureHash={digest(cfg['secret'], message)}"


def expired(created):
    return now() >= datetime.strptime(created, TIMESTAMP).replace(tzinfo=VN_TZ) + PAY_WINDOW


def normalized_ip(value):
    return str(ip_address(value or "127.0.0.1"))


def pipe_message(params, fields):
    return "|".join("" if params.get(key) is None else str(params[key]) for key in fields)


def query_payload(cfg, reference, created):
    params = {
        "vnp_RequestId": secrets.token_hex(16), "vnp_Version": "2.1.0", "vnp_Command": "querydr",
        "vnp_TmnCode": cfg["merchant"], "vnp_TxnRef": reference, "vnp_TransactionDate": created,
        "vnp_CreateDate": now().strftime(TIMESTAMP), "vnp_IpAddr": cfg["query_ip"],
        "vnp_OrderInfo": f"Tra cuu {reference}",
    }
    params["vnp_SecureHash"] = digest(cfg["secret"], pipe_message(params, QUERY_REQUEST_FIELDS))
    return params


def verify_query(params, secret):
    signature = params.get("vnp_SecureHash")
    fields = QUERY_RESPONSE_FIELDS + PROMOTION_FIELDS
    field_orders = [fields]
    # The PAY spec omits optional promotion fields in its older response format.
    if all(params.get(key) in (None, "") for key in PROMOTION_FIELDS):
        field_orders.append(QUERY_RESPONSE_FIELDS)

    candidates = [params]
    amount = params.get("vnp_Amount")
    integer_amount = query_amount(amount)
    if isinstance(amount, str) and "." in amount and integer_amount is not None:
        # An exact whole-number decimal and its integer form describe the
        # same amount in units of VND × 100. Let the provider HMAC decide.
        candidates.append({**params, "vnp_Amount": str(integer_amount)})
    return any(matches(signature, digest(secret, pipe_message(candidate, order)))
               for candidate in candidates for order in field_orders)


def query_amount(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,12}\.0{1,12}", value):
        return int(value.split(".", 1)[0])
    return numeric(value, 12)


def query_error_message(value, private_values):
    """Allow short prose, not echoed requests or identifiers, in Flask logs."""
    if not isinstance(value, str) or not value or len(value) > 180:
        return None
    message = " ".join(value.split())
    if not message or not all(char.isalpha() or char.isdecimal() or char in " .,:;?!()-" for char in message):
        return None
    if any(str(private).casefold() in message.casefold() for private in private_values if private):
        return None
    if re.search(r"[a-zA-Z0-9]{24,}|\d(?:[ .-]*\d){3,}", message):
        return None
    return message


def query_diagnostics(params, merchant, reference, amount, *, provider_message=None):
    """Report response shape without logging any key, signature, or identifier."""
    signature = params.get("vnp_SecureHash")
    fields = QUERY_RESPONSE_FIELDS + PROMOTION_FIELDS
    amount_value = query_amount(params.get("vnp_Amount"))

    def safe_code(key):
        value = code(params.get(key))
        return value if isinstance(value, str) and re.fullmatch(r"[0-9]{2}", value) else None

    return {
        "response_code": safe_code("vnp_ResponseCode"),
        "provider_message": provider_message,
        "transaction_status": safe_code("vnp_TransactionStatus"),
        "signature_length": len(signature) if isinstance(signature, str) else None,
        "signature_hex": bool(isinstance(signature, str) and re.fullmatch(r"[0-9a-fA-F]{128}", signature)),
        "merchant_matches": params.get("vnp_TmnCode") == merchant,
        "reference_matches": params.get("vnp_TxnRef") == reference,
        "amount_matches": amount_value == amount * 100,
        "fields": {key: type(params[key]).__name__ for key in fields if key in params},
    }


def numeric(value, max_length):
    if isinstance(value, (int, str)) and not isinstance(value, bool):
        if re.fullmatch(r"[0-9]{1," + str(max_length) + r"}", str(value)):
            return int(value)
    return None



def code(value):
    """Normalize a two-digit protocol code after verifying the raw response."""
    if type(value) is int and 0 <= value <= 99:
        return f"{value:02d}"
    return value
