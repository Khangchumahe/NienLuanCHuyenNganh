"""Independent loopback-only payment simulator. Never enter real financial data."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
import json
from contextlib import contextmanager
from urllib.request import Request, urlopen
from flask import Flask, request, jsonify, render_template_string, abort, redirect
from dotenv import load_dotenv

load_dotenv()
app=Flask(__name__)
app.config["MAX_CONTENT_LENGTH"]=32768
MERCHANT="AURA_LOCAL_MOCK"
ACCESS="aura-mock-access"
ORIGIN="http://127.0.0.1:5001"
CALLBACK="http://127.0.0.1:5000/payment/gateway/callback/momo"
DB=os.environ.get("AURA_MOCK_DB","mock_payment.sqlite3")
CREATE_KEYS=("accessKey","amount","extraData","ipnUrl","orderId","orderInfo","partnerCode","redirectUrl","requestId","requestType")
QUERY_KEYS=("accessKey","orderId","partnerCode","requestId")
IPN_KEYS=("accessKey","amount","extraData","message","orderId","orderInfo","orderType","partnerCode","payType","requestId","responseTime","resultCode","transId")
MESSAGES={0:"Thanh toán thành công",1000:"Đang chờ thanh toán",1001:"Số dư không đủ",1005:"Giao dịch hết hạn",1006:"Đã hủy thanh toán",1010:"Thẻ bị khóa",1011:"Thẻ hết hạn"}
ACCOUNTS=[
 ("wallet_ok","captureWallet","Ví mẫu · Đủ tiền",50000000,0),
 ("wallet_low","captureWallet","Ví mẫu · Không đủ tiền",0,0),
 ("atm_ok","payWithATM","ATM mẫu · Đủ tiền",50000000,0),
 ("atm_low","payWithATM","ATM mẫu · Không đủ tiền",0,0),
 ("atm_locked","payWithATM","ATM mẫu · Bị khóa",50000000,1010),
 ("atm_expired","payWithATM","ATM mẫu · Hết hạn",50000000,1011),
 ("cc_ok","payWithCC","Visa mẫu · Đủ tiền",50000000,0),
 ("cc_low","payWithCC","Visa mẫu · Không đủ tiền",0,0),
 ("cc_locked","payWithCC","Visa mẫu · Bị khóa",50000000,1010),
 ("cc_expired","payWithCC","Visa mẫu · Hết hạn",50000000,1011),
]

def signature(data, keys):
    secret=os.environ.get("AURA_MOCK_SECRET","").strip()
    if len(secret)<32:
        raise RuntimeError("AURA_MOCK_SECRET must contain at least 32 characters")
    return hmac.new(secret.encode(), "&".join(f"{k}={data[k]}" for k in keys).encode(), hashlib.sha256).hexdigest()

@contextmanager
def db():
    c=sqlite3.connect(DB,timeout=10)
    c.row_factory=sqlite3.Row
    try:
        with c:
            c.execute("BEGIN IMMEDIATE")
            yield c
    finally:
        c.close()

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS accounts (
            id TEXT PRIMARY KEY, method TEXT NOT NULL, label TEXT NOT NULL,
            balance INTEGER NOT NULL CHECK(balance>=0), blocked_code INTEGER NOT NULL)""")
        c.executemany("INSERT OR IGNORE INTO accounts VALUES(?,?,?,?,?)",ACCOUNTS)
        c.execute("""CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY, order_id TEXT UNIQUE NOT NULL, request_id TEXT NOT NULL,
            amount INTEGER NOT NULL CHECK(amount>0), method TEXT NOT NULL,
            info TEXT NOT NULL, redirect_url TEXT NOT NULL, token TEXT UNIQUE NOT NULL,
            expires INTEGER NOT NULL, result_code INTEGER NOT NULL DEFAULT 1000,
            account_id TEXT REFERENCES accounts(id))""")

def signed_request(keys):
    data=request.get_json(silent=True)
    if not isinstance(data,dict) or data.get("partnerCode")!=MERCHANT:
        abort(403)
    try:
        expected=signature({**data,"accessKey":ACCESS},keys)
        if not isinstance(data.get("signature"),str) or not hmac.compare_digest(expected,data["signature"]):
            abort(403)
    except (KeyError,TypeError):
        abort(400)
    return data

def expire(c,row):
    if row["result_code"]==1000 and row["expires"]<=int(time.time()):
        c.execute("UPDATE transactions SET result_code=1005 WHERE id=? AND result_code=1000",(row["id"],))
        return c.execute("SELECT * FROM transactions WHERE id=?",(row["id"],)).fetchone()
    return row

def lookup(c,token):
    row=c.execute("SELECT * FROM transactions WHERE token=?",(token,)).fetchone()
    if not row:
        abort(404)
    return expire(c,row)

def result(row,request_id=None):
    return {"partnerCode":MERCHANT,"orderId":row["order_id"],"requestId":request_id or row["request_id"],
            "amount":row["amount"],"resultCode":row["result_code"],"transId":row["id"],
            "message":MESSAGES[row["result_code"]]}

def notify(row):
    data={**result(row),"extraData":"","orderInfo":row["info"],"orderType":"momo_wallet",
          "payType":row["method"],"responseTime":int(time.time()*1000)}
    data["signature"]=signature({**data,"accessKey":ACCESS},IPN_KEYS)
    try:
        req=Request(CALLBACK,data=json.dumps(data).encode(),headers={"Content-Type":"application/json"},method="POST")
        with urlopen(req,timeout=3) as response:
            return response.status==204
    except OSError:
        return False

@app.after_request
def headers(response):
    response.headers["Cache-Control"]="no-store"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Content-Security-Policy"]="default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
    return response

@app.get("/health")
def health():
    return jsonify(service="AURA mock payment",status="ok")

@app.post("/api/create")
def create():
    d=signed_request(CREATE_KEYS)
    if (type(d.get("amount")) is not int or not 1000<=d["amount"]<=50000000
        or d.get("requestType") not in ("captureWallet","payWithATM","payWithCC")
        or d.get("extraData")!="" or d.get("ipnUrl")!=CALLBACK
        or not isinstance(d.get("redirectUrl"),str)
        or not re.fullmatch(r"http://127[.]0[.]0[.]1:5000/payment/gateway/return/[1-9][0-9]*",d["redirectUrl"])
        or not isinstance(d.get("orderId"),str) or not re.fullmatch(r"AURA-[a-f0-9]{24}",d["orderId"])
        or not isinstance(d.get("requestId"),str) or not isinstance(d.get("orderInfo"),str)):
        abort(400)
    with db() as c:
        row=c.execute("SELECT * FROM transactions WHERE order_id=?",(d["orderId"],)).fetchone()
        if row:
            if (row["request_id"],row["amount"],row["method"],row["redirect_url"])!=(d["requestId"],d["amount"],d["requestType"],d["redirectUrl"]):
                abort(409)
        else:
            c.execute("INSERT INTO transactions(id,order_id,request_id,amount,method,info,redirect_url,token,expires) VALUES(?,?,?,?,?,?,?,?,?)",
                      (secrets.randbelow(2**52-1)+1,d["orderId"],d["requestId"],d["amount"],d["requestType"],d["orderInfo"],d["redirectUrl"],secrets.token_hex(32),int(time.time())+900))
            row=c.execute("SELECT * FROM transactions WHERE order_id=?",(d["orderId"],)).fetchone()
    return jsonify(partnerCode=MERCHANT,orderId=row["order_id"],requestId=row["request_id"],amount=row["amount"],resultCode=0,payUrl=ORIGIN+"/pay/"+row["token"])

@app.post("/api/query")
def query():
    d=signed_request(QUERY_KEYS)
    with db() as c:
        row=c.execute("SELECT * FROM transactions WHERE order_id=?",(d["orderId"],)).fetchone()
        if not row:
            abort(404)
        row=expire(c,row)
    return jsonify(result(row,d["requestId"]))

PAGE="""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AURA · Cổng thanh toán mô phỏng</title>
<style>body{font:16px system-ui,sans-serif;background:#f5f2f4;color:#292329;margin:0;padding:24px}main{max-width:480px;margin:auto;background:white;border-radius:16px;padding:24px;box-shadow:0 6px 25px #0001}h1{font-size:24px;color:#8c245d}small{color:#555}label{display:block;border:1px solid #ddd;border-radius:8px;padding:12px;margin:8px 0}input[type=text]{box-sizing:border-box;width:100%;padding:12px;border:1px solid #aaa;border-radius:8px}button,a.back{display:block;box-sizing:border-box;width:100%;padding:13px;margin-top:12px;border:0;border-radius:8px;text-align:center;font:inherit;color:white;background:#8c245d;text-decoration:none;cursor:pointer}button.secondary{background:#eee;color:#222}.error{color:#b91c1c}.ok{color:#167043}</style></head>
<body><main><h1>AURA Payment</h1><p><strong>Cổng mô phỏng độc lập</strong> · Không phải dịch vụ MoMo. Chỉ dùng dữ liệu mẫu, không thu tiền thật.</p><hr>
<p>Mã giao dịch: {{ row.order_id }}</p><h2>{{ "{:,}".format(row.amount).replace(",",".") }} đ</h2>
{% if row.result_code == 1000 %}
{% if error %}<p class="error" role="alert">{{ error }}</p>{% endif %}
<form method="post"><h3>Nguồn tiền thử nghiệm</h3>
{% for a in accounts %}<label><input type="radio" name="account" value="{{ a.id }}" {% if loop.first %}checked{% endif %}> {{ a.label }}<br><small>Số dư: {{ "{:,}".format(a.balance).replace(",",".") }} đ</small></label>{% endfor %}
<p>OTP mẫu: 111111</p><input name="otp" type="text" inputmode="numeric" maxlength="6" autocomplete="off" placeholder="Nhập OTP mẫu" aria-label="OTP mẫu">
<button name="action" value="pay">Xác nhận thanh toán</button><button class="secondary" name="action" value="cancel">Hủy giao dịch</button></form>
{% else %}<h2 class="{{ 'ok' if row.result_code == 0 else 'error' }}">{{ message }}</h2><a class="back" href="{{ row.redirect_url }}">Về cửa hàng</a>{% endif %}
</main></body></html>"""

@app.route("/pay/<token>",methods=["GET","POST"])
def pay(token):
    if not re.fullmatch(r"[a-f0-9]{64}",token):
        abort(404)
    error=""
    with db() as c:
        row=lookup(c,token)
        if request.method=="POST" and row["result_code"]==1000:
            if request.headers.get("Origin")!=ORIGIN:
                abort(403)
            action=request.form.get("action")
            if action=="cancel":
                c.execute("UPDATE transactions SET result_code=1006 WHERE id=?",(row["id"],))
            elif action=="pay":
                a=c.execute("SELECT * FROM accounts WHERE id=? AND method=?",(request.form.get("account"),row["method"])).fetchone()
                if not a:
                    error="Chọn nguồn tiền mẫu hợp lệ."
                elif request.form.get("otp")!="111111":
                    error="OTP mẫu không chính xác."
                else:
                    code=a["blocked_code"]
                    if not code:
                        updated=c.execute("UPDATE accounts SET balance=balance-? WHERE id=? AND balance>=?",(row["amount"],a["id"],row["amount"]))
                        code=0 if updated.rowcount==1 else 1001
                    c.execute("UPDATE transactions SET result_code=?,account_id=? WHERE id=?",(code,a["id"],row["id"]))
            else:
                abort(400)
        row=c.execute("SELECT * FROM transactions WHERE id=?",(row["id"],)).fetchone()
        accounts=c.execute("SELECT * FROM accounts WHERE method=? ORDER BY rowid",(row["method"],)).fetchall()
    if row["result_code"]!=1000:
        notify(row)
    return render_template_string(PAGE,row=row,accounts=accounts,error=error,message=MESSAGES[row["result_code"]])

if __name__=="__main__":
    if os.environ.get("APP_ENV")!="development" or os.environ.get("PAYMENT_MODE")!="mock":
        raise SystemExit("Set APP_ENV=development and PAYMENT_MODE=mock in .env")
    signature({},())
    init_db()
    app.run(host="127.0.0.1",port=5001,debug=False)
