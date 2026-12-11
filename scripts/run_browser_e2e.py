"""Run real-browser E2E against isolated Flask/SQLite and built React.

No production/demo database, external LLM, real payment, or manual clicks.
Run directly (not pytest: the project's conftest deliberately blocks sockets).
"""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import traceback
from datetime import datetime, timezone
from contextlib import closing
from urllib.request import build_opener, ProxyHandler
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend-ecommerce"
SKU = "DEMO-AO-NAM-01-S"
PASSWORD = "E2E-only-password-123!"
NAME = "AURA Browser Test"
PHONE = "0901234567"
ADDRESS = "Dia chi thu nghiem E2E"
REPORT_ROOT = ROOT / "artifacts" / "e2e"

# Seed into a fresh directory; serve its images without writing repository assets.
SERVER = """
import os
from pathlib import Path
from database.db import ensure_schema
from seed_products import seed_catalog
db=Path(os.environ['AURA_DB_PATH'])
assert db.name=='aura-e2e-marker.sqlite' and not db.exists()
ensure_schema()
static=db.parent/'static'
assert seed_catalog(db,write_index_html=False,image_dir=static/'images/demo-products')['inserted']==150
from app import app
app.static_folder=str(static)
@app.get('/api/e2e-ready')
def e2e_ready():
    return {'marker':os.environ['AURA_E2E_MARKER']}
app.run(host='127.0.0.1',port=int(os.environ['AURA_E2E_BACKEND_PORT']),debug=False,use_reloader=False)
"""

def port_free(port):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", port))

def wait_ready(url, process, predicate, timeout=60):
    opener = build_opener(ProxyHandler({}))
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Server exited ({process.returncode}): {url}")
        try:
            with opener.open(url, timeout=2) as response:
                if predicate(json.load(response)):
                    return
        except (OSError, ValueError):
            pass
        time.sleep(.25)
    raise RuntimeError(f"Server not ready: {url}")

def test_env(db, marker):
    env = {k:v for k,v in os.environ.items() if not k.startswith(('AURA_GATEWAY_','AURA_MOMO_','AURA_ZALOPAY_','AURA_VNPAY_'))}
    for key in list(env):
        if key in {"GOOGLE_API_KEY","GEMINI_API_KEY","FLASK_SECRET_KEY","SECRET_KEY",
                   "AURA_EMBEDDING_MODEL", "AURA_OLLAMA_URL",
                   "ZALOPAY_KEY1","ZALOPAY_KEY2","MOMO_ACCESS_KEY","MOMO_SECRET_KEY",
                   "CORS_ORIGINS","TRUST_PROXY","FLASK_COOKIE_SECURE","FLASK_COOKIE_SAMESITE",
                   "MAX_PENDING_ORDERS_PER_USER","AURA_LLM_DEBUG","WERKZEUG_RUN_MAIN"}:
            env.pop(key, None)
    env.update(APP_ENV="test", AURA_DB_PATH=str(db), CHATBOT_MODE="rules",
               PYTHON_DOTENV_DISABLED="1", AURA_SKIP_AUTO_BACKUP="1",
               DISABLE_ORDER_EXPIRY_SCHEDULER="1", ALLOW_PAYMENT_SIMULATION="1",
               SECRET_KEY=secrets.token_hex(32), ZALOPAY_KEY1=secrets.token_hex(32),
               ZALOPAY_KEY2=secrets.token_hex(32), FLASK_DEBUG="0",
               AURA_E2E="1", AURA_E2E_BACKEND_PORT="5500", AURA_E2E_MARKER=marker,
               GEMINI_API_KEY="", GOOGLE_API_KEY="", NO_PROXY="127.0.0.1,localhost")
    return env

def stop(proc):
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=8)

class Suite:
    def __init__(self, browser, expect, db, base, artifacts):
        self.browser, self.expect, self.db, self.base, self.artifacts = browser, expect, db, base, artifacts
        self.results = []
        self.contexts = []
        self.page = None
        self.errors = []

    def new_page(self):
        ctx = self.browser.new_context(base_url=self.base, service_workers="block",
                                       viewport={"width":1440,"height":960})
        self.contexts.append(ctx)
        # No CDN, third-party payment gateway, or remote image requests.
        ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(self.base+"/") else route.abort())
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page = page
        return page

    def run(self, name, case):
        started = time.monotonic()
        self.errors = []
        self.page = None
        print(f"RUN  {name}", flush=True)
        try:
            case()
            assert not self.errors, f"Uncaught browser errors: {self.errors}"
            row = {"name":name,"status":"PASS"}
        except Exception as exc:
            row = {"name":name,"status":"FAIL","error":str(exc),"traceback":traceback.format_exc()}
            if self.page is not None:
                try:
                    self.page.screenshot(path=str(self.artifacts/(name+".png")),full_page=True,timeout=5000)
                    row["screenshot"] = name+".png"
                except Exception:
                    pass
        finally:
            for ctx in self.contexts:
                ctx.close()
            self.contexts.clear()
        row["seconds"] = round(time.monotonic()-started,3)
        self.results.append(row)
        print(f"{row['status']} {name} ({row['seconds']}s)", flush=True)
        if row["status"] == "FAIL":
            print(row["error"], flush=True)

    def api(self, page, path):
        response = page.request.get(path)
        assert response.ok, f"GET {path}: {response.status}"
        body=response.json()
        assert body["success"] is True, path
        return body.get("data",body)

    def stock(self, variant):
        with closing(sqlite3.connect(self.db)) as conn:
            return conn.execute("SELECT stock_quantity FROM product_variants WHERE id=?",(variant,)).fetchone()[0]

    def product(self, page):
        products=self.api(page,"/api/products")["products"]
        assert len(products)==150, len(products)
        for product in products:
            for variant in product["variants"]:
                if variant["sku"]==SKU:
                    return product,variant
        raise AssertionError("Missing seeded SKU")

    def goto(self,page,path):
        page.goto(self.base+"/#"+path)

    def click_response(self,page,path,button,status):
        with page.expect_response(lambda r: r.url==self.base+path and r.request.method=="POST") as pending:
            button.click()
        response=pending.value
        assert response.status==status, f"{path}: expected {status}, got {response.status}"
        return response.json()

    def register_api(self,page):
        email=f"e2e-{uuid4().hex}@example.test"
        r=page.request.post("/api/auth/register",data={"email":email,"password":PASSWORD,"full_name":NAME,"phone":PHONE})
        assert r.status==201, r.status
        return email

    def login_api(self,page,email):
        r=page.request.post("/api/auth/login",data={"email":email,"password":PASSWORD})
        assert r.ok, r.status

    def register_form(self,page,email,status):
        page.get_by_role("tab",name="Tạo tài khoản").click()
        page.locator('input[autocomplete="name"]').fill(NAME)
        page.locator('input[type="email"]').fill(email)
        page.locator('input[autocomplete="new-password"]').fill(PASSWORD)
        page.locator('input[type="tel"]').fill(PHONE)
        return self.click_response(page,"/api/auth/register",page.locator('form button[type="submit"]'),status)

    def login_form(self,page,email,password,status):
        page.get_by_role("tab",name="Đăng nhập").click()
        page.locator('input[type="email"]').fill(email)
        page.locator('input[autocomplete="current-password"]').fill(password)
        return self.click_response(page,"/api/auth/login",page.locator('form button[type="submit"]'),status)

    def catalog_stylist(self):
        p=self.new_page()
        product,variant=self.product(p)
        categories=self.api(p,"/api/categories")["categories"]
        assert len(categories)==6
        self.goto(p,"/")
        first = self.api(p, "/api/products")["products"][0]
        self.expect(p.get_by_role("heading", name=first["name"], exact=True).first).to_be_visible()
        self.goto(p,"/catalog")
        self.expect(p.get_by_text("150 sản phẩm",exact=True)).to_be_visible()
        nav=p.get_by_role("navigation",name="Danh mục sản phẩm")
        for category in categories:
            nav.get_by_role("button",name=category["name"],exact=True).click()
            self.expect(p).to_have_url(re.compile(r"cat="+str(category["id"])+r"$"))
            self.expect(p.get_by_text("25 sản phẩm",exact=True)).to_be_visible()
            # Wait for fresh catalog; matching count alone cannot distinguish categories.
            self.expect(p.locator('a[href^="#/product/"] h3')).to_have_count(24)
            expected=self.api(p,"/api/products?category_id="+str(category["id"]))["products"][0]["name"]
            self.expect(p.get_by_role("heading",name=expected,exact=True)).to_be_visible()
        nav.get_by_role("button",name="Tất cả",exact=True).click()
        p.get_by_role("textbox",name="Tìm sản phẩm").fill("Áo Sơ Mi Nam Oxford")
        p.get_by_role("button",name="Tìm kiếm",exact=True).click()
        p.get_by_role("heading",name=product["name"],exact=True).click()
        self.expect(p.get_by_role("heading",name=product["name"],exact=True)).to_be_visible()
        p.get_by_role("button",name=re.compile(SKU+r"\b")).click()
        p.get_by_role("link",name="Hỏi Stylist",exact=True).click()
        self.expect(p.get_by_role("textbox",name="Tin nhắn")).to_have_value(re.compile(SKU))
        with p.expect_response(lambda r:r.url.endswith("/api/ai/chat") and r.request.method=="POST") as pending:
            p.get_by_role("button",name="Gửi",exact=True).click()
        response=pending.value
        assert response.ok
        sent=response.request.post_data_json
        assert sent["product_id"]==product["id"]
        answer=response.json()["data"]["answer"]
        assert str(self.stock(variant["id"])) in answer, answer
        self.expect(p.get_by_text(answer,exact=True)).to_be_visible()
        p.get_by_role("button",name="Cuộc tư vấn mới").click()
        p.get_by_role("textbox",name="Tin nhắn").fill("Tìm áo sơ mi nam dưới 500k")
        with p.expect_response(lambda r:r.url.endswith("/api/ai/chat") and r.request.method=="POST") as pending:
            p.get_by_role("button",name="Gửi",exact=True).click()
        body=pending.value.json()["data"]
        assert body["recommended_products"], "No backend recommendations"
        recommended=body["recommended_products"][0]
        # RAG groups color variants under a base name; catalog detail is a
        # concrete product. Verify the representative ID, group membership,
        # price, and exact concrete name using the real catalog contract.
        assert recommended["id"] in recommended.get("product_ids",[recommended["id"]])
        concrete=self.api(p,"/api/products/"+str(recommended["id"]))["product"]
        assert concrete["id"]==recommended["id"]
        assert concrete["name"]==recommended["name"] or concrete["name"].startswith(recommended["name"]+" "), (recommended,concrete["name"])
        price=concrete["discount_price"] if concrete["discount_price"] is not None else concrete["price"]
        assert recommended["price"]==price, (recommended["price"],price)
        card=p.locator("article").filter(has=p.locator(f'a[href="#/product/{recommended["id"]}"]'))
        self.expect(card.get_by_text(recommended["name"],exact=True)).to_be_visible()
        card.get_by_role("link",name="Xem chi tiết sản phẩm",exact=True).click()
        self.expect(p).to_have_url(re.compile(r"#/product/"+str(recommended["id"])+r"$"))
        self.expect(p.get_by_role("heading",name=concrete["name"],exact=True)).to_be_visible()
        self.expect(p.get_by_text(f"{round(price):,}".replace(",","."),exact=False).first).to_be_visible()

    def auth(self):
        p=self.new_page()
        email=f"e2e-{uuid4().hex}@example.test"
        self.goto(p,"/account")
        self.expect(p).to_have_url(re.compile(r"#/login\?next="))
        self.register_form(p,email,201)
        self.expect(p.get_by_role("status")).to_contain_text("Đã tạo tài khoản")
        self.register_form(p,email,400)
        self.expect(p.get_by_role("alert").first).to_be_visible()
        self.login_form(p,email,"wrong-password",401)
        self.expect(p.get_by_role("alert").first).to_be_visible()
        self.login_form(p,email,PASSWORD,200)
        self.expect(p).to_have_url(re.compile(r"#/account$"))
        self.expect(p.get_by_text(email,exact=True)).to_be_visible()
        self.expect(p.get_by_text(NAME,exact=True)).to_be_visible()
        self.expect(p.get_by_text("CUSTOMER",exact=True)).to_be_visible()
        p.reload()
        self.expect(p.get_by_text(email,exact=True)).to_be_visible()
        p.get_by_role("link",name="Xem hồ sơ").click()
        self.expect(p.get_by_role("heading",name="Hồ sơ khách hàng")).to_be_visible()
        storage=p.evaluate("JSON.stringify(Object.fromEntries(Object.entries(localStorage)))")
        assert PASSWORD not in storage and email not in storage and "csrf" not in storage.lower()
        self.click_response(p,"/api/auth/logout",p.get_by_role("button",name="Đăng xuất",exact=True),200)
        assert p.request.get("/api/auth/me").status==401
        self.goto(p,"/account")
        self.expect(p).to_have_url(re.compile(r"#/login\?next="))

    def customer_profile(self):
        p=self.new_page()
        email=self.register_api(p)
        self.login_api(p,email)
        initial=self.api(p,"/api/auth/me")["user"]
        self.goto(p,"/profile")
        self.expect(p.get_by_role("heading",name="Cập nhật hồ sơ")).to_be_visible()
        name=p.get_by_label("Họ tên",exact=True)
        phone=p.get_by_label("Điện thoại",exact=True)
        submit=p.get_by_role("button",name="Lưu hồ sơ",exact=True)
        self.expect(name).to_have_value(NAME)
        self.expect(phone).to_have_value(PHONE)
        self.expect(submit).to_be_disabled()
        # Missing CSRF must be denied; no changes in the database.
        denied=p.request.patch("/api/customer/profile",data={"full_name":"No CSRF","phone":""})
        assert denied.status==403,denied.status
        assert self.api(p,"/api/auth/me")["user"]["full_name"]==NAME
        updated_name="AURA Profile Updated"
        updated_phone="0987654321"
        name.fill(updated_name)
        phone.fill(updated_phone)
        p.get_by_role("button",name="Hoàn tác chỉnh sửa").click()
        self.expect(name).to_have_value(NAME)
        self.expect(phone).to_have_value(PHONE)
        name.fill("   ")
        submit.click()
        self.expect(p.get_by_role("alert").filter(has_text="Họ tên")).to_be_visible()
        assert self.api(p,"/api/auth/me")["user"]["full_name"]==NAME
        name.fill(updated_name)
        phone.fill(updated_phone)
        with p.expect_response(lambda r:r.url==self.base+"/api/customer/profile" and r.request.method=="PATCH") as pending:
            submit.click()
        response=pending.value
        assert response.status==200,response.status
        assert response.request.post_data_json=={"full_name":updated_name,"phone":updated_phone}
        assert response.request.headers.get("x-csrf-token")
        self.expect(p.get_by_text("Đã cập nhật hồ sơ.",exact=True)).to_be_visible()
        self.expect(p.locator("dl").get_by_text(updated_name,exact=True)).to_be_visible()
        me=self.api(p,"/api/auth/me")["user"]
        assert me["id"]==initial["id"] and me["email"]==email and me["role"]=="CUSTOMER"
        assert me["full_name"]==updated_name and me["phone"]==updated_phone
        with closing(sqlite3.connect(self.db)) as conn:
            assert conn.execute("SELECT full_name,phone,email,role FROM users WHERE id=?",(me["id"],)).fetchone()==(updated_name,updated_phone,email,"CUSTOMER")
        p.reload()
        self.expect(name).to_have_value(updated_name)
        self.expect(phone).to_have_value(updated_phone)
        # Phone can be cleared under the actual backend contract.
        phone.fill("")
        with p.expect_response(lambda r:r.url==self.base+"/api/customer/profile" and r.request.method=="PATCH") as pending:
            submit.click()
        assert pending.value.status==200
        self.expect(p.get_by_text("Đã cập nhật hồ sơ.",exact=True)).to_be_visible()
        assert self.api(p,"/api/auth/me")["user"]["phone"] in ("",None)
        storage=p.evaluate("JSON.stringify(Object.fromEntries(Object.entries(localStorage)))")
        assert updated_name not in storage and updated_phone not in storage and email not in storage and "csrf" not in storage.lower()
        other=self.new_page()
        assert other.request.patch("/api/customer/profile",data={"full_name":"Anonymous","phone":""}).status==401
        other_email=self.register_api(other)
        self.login_api(other,other_email)
        other_me=self.api(other,"/api/auth/me")
        # Spoofed ID/role/email cannot change the original owner or privileges.
        response=other.request.patch("/api/customer/profile",data={"full_name":"Other Customer","phone":"","user_id":me["id"],"role":"ADMIN","email":email},headers={"X-CSRF-Token":other_me["csrf_token"]})
        assert response.status==200,response.status
        actual=self.api(other,"/api/auth/me")["user"]
        assert actual["id"]==other_me["user"]["id"] and actual["role"]=="CUSTOMER" and actual["email"]==other_email
        assert self.api(p,"/api/auth/me")["user"]["full_name"]==updated_name

    def add(self,p,product,variant,quantity=1):
        self.goto(p,"/product/"+str(product["id"]))
        p.get_by_role("button",name=re.compile(re.escape(variant["sku"])+r"\b")).click()
        old=p.evaluate("""id => (JSON.parse(localStorage.getItem('aura-fashion:cart-ui4') || '[]').find(x=>x.variant_id===id)?.quantity || 0)""",variant["id"])
        p.get_by_role("spinbutton",name="Số lượng mua").fill(str(quantity))
        p.get_by_role("button",name="Thêm vào giỏ",exact=True).click()
        p.wait_for_function("""arg => (JSON.parse(localStorage.getItem('aura-fashion:cart-ui4') || '[]').find(x=>x.variant_id===arg.id)?.quantity || 0) === arg.qty""",arg={"id":variant["id"],"qty":old+quantity})
        self.expect(p.get_by_text("Đã thêm sản phẩm vào giỏ hàng",exact=True).first).to_be_visible()

    def cart(self):
        p=self.new_page()
        product,v=self.product(p)
        before=self.stock(v["id"])
        self.add(p,product,v,2)
        self.add(p,product,v,1)
        second=next(x for x in product["variants"] if x["size"]=="M")
        self.add(p,product,second,1)
        self.goto(p,"/cart")
        self.expect(p.get_by_role("heading",name="Giỏ hàng (4)")).to_be_visible()
        price=round(product["discount_price"] if product["discount_price"] is not None else product["price"])
        self.expect(p.get_by_text(f"{price*4:,}".replace(",","."),exact=False).first).to_be_visible()
        p.get_by_role("button",name=f"Giảm số lượng biến thể {v['id']}").click()
        self.expect(p.get_by_role("heading",name="Giỏ hàng (3)")).to_be_visible()
        p.get_by_role("button",name=f"Tăng số lượng biến thể {v['id']}").click()
        p.reload()
        self.expect(p.get_by_role("heading",name="Giỏ hàng (4)")).to_be_visible()
        rows=p.evaluate("JSON.parse(localStorage.getItem('aura-fashion:cart-ui4'))")
        assert sorted(x["quantity"] for x in rows)==[1,3]
        assert all(set(x)=={"product_id","variant_id","quantity"} for x in rows)
        assert self.stock(v["id"])==before
        self.goto(p,"/product/"+str(product["id"]))
        p.get_by_role("button",name=re.compile(SKU+r"\b")).click()
        p.get_by_role("spinbutton",name="Số lượng mua").fill(str(before))
        self.expect(p.get_by_role("button",name="Thêm vào giỏ",exact=True)).to_be_disabled()
        xl=next(x for x in product["variants"] if x["size"]=="XL")
        p.get_by_role("button",name=re.compile(re.escape(xl["sku"])+r"\b")).click()
        p.get_by_role("spinbutton",name="Số lượng mua").fill("21")
        self.expect(p.get_by_role("button",name="Thêm vào giỏ",exact=True)).to_be_disabled()
        self.goto(p,"/cart")
        p.get_by_role("button",name="Xóa",exact=True).first.click()
        self.expect(p.get_by_role("button",name="Xóa",exact=True)).to_have_count(1)
        p.get_by_role("button",name="Xóa giỏ hàng",exact=True).click()
        self.expect(p.get_by_text("Giỏ hàng đang trống.",exact=True)).to_be_visible()

    def create_order(self,p):
        product,variant=self.product(p)
        before=self.stock(variant["id"])
        self.add(p,product,variant)
        self.goto(p,"/cart")
        p.get_by_role("link",name="Tiến hành tạo đơn").click()
        self.expect(p.get_by_role("heading",name="Thông tin đặt hàng")).to_be_visible()
        p.get_by_label("Họ tên",exact=True).fill(NAME)
        p.get_by_label("Điện thoại",exact=True).fill(PHONE)
        p.get_by_label("Địa chỉ",exact=True).fill(ADDRESS)
        submit=p.get_by_role("button",name="Xác nhận tạo đơn")
        self.expect(submit).to_be_disabled()
        p.get_by_role("checkbox").check()
        body=self.click_response(p,"/api/customer/checkout",submit,201)
        data=body.get("data",body)
        assert data["status"]=="PENDING_PAYMENT"
        assert data["total_amount"]==round(product["discount_price"] if product["discount_price"] is not None else product["price"])
        self.expect(p.get_by_text(data["order_code"],exact=True)).to_be_visible()
        assert self.stock(variant["id"])==before-1
        p.get_by_role("link",name="Tiếp tục thanh toán").click()
        self.expect(p.get_by_text("Trạng thái: PENDING_PAYMENT",exact=True)).to_be_visible()
        p.reload()
        self.expect(p.get_by_text(re.compile(data["transaction_code"]))).to_be_visible()
        return data,variant,before

    def pay(self,p,sample,otp,status,code=None):
        methods=self.api(p,"/api/payment/test-cards")
        fixture=next(x for x in methods["cards"] if x["id"]==sample)
        p.get_by_label("Phương thức mẫu").select_option(sample)
        number=p.get_by_label("Số thẻ mẫu",exact=True)
        self.expect(number).to_have_value("")
        number.fill(fixture["card_number"])
        p.get_by_label("Ngày hết hạn",exact=True).fill("01/20" if code=="EXPIRED_CARD" else fixture["expiry_date"])
        if fixture["category"]=="CREDIT":
            p.get_by_label("CVV mẫu",exact=True).fill("999" if code=="INVALID_CVV" else fixture["cvv"])
        else:
            self.expect(p.get_by_label("CVV mẫu",exact=True)).to_have_count(0)
        p.get_by_label("OTP thử nghiệm",exact=True).fill(otp)
        with p.expect_response(lambda r:r.url==self.base+"/api/payment/process-card" and r.request.method=="POST") as pending:
            p.get_by_role("button",name="Xác nhận thanh toán",exact=True).click()
        response=pending.value
        assert response.status==status,response.status
        sent=response.request.post_data_json
        assert sent["otp"]==otp and "amount" not in sent
        assert sent["card_data"]["card_number"]==fixture["card_number"].replace(" ","")
        assert sent["card_data"]["expiry_date"]==("01/20" if code=="EXPIRED_CARD" else fixture["expiry_date"])
        assert sent["card_data"]["cvv"]==("999" if code=="INVALID_CVV" else fixture["cvv"])
        body=response.json()
        assert re.search(r"#/order/[1-9]\d*$",p.url),p.url
        if code:
            assert body["error_code"]==code, body
        # Ensure the authoritative read-back and newly mounted panel have settled.
        if status==200:
            self.expect(p.get_by_text("Trạng thái: PAID",exact=True)).to_be_visible()
            self.expect(p.get_by_role("heading",name="Thanh toán mô phỏng",exact=True)).to_have_count(0)
        else:
            self.expect(p.get_by_role("status").filter(has_text=re.compile("OTP|từ chối|CVV|hết hạn"))).to_be_visible()
            self.expect(p.get_by_label("Phương thức mẫu")).to_have_value("")
            self.expect(p.get_by_text("Trạng thái: PENDING_PAYMENT",exact=True)).to_be_visible()

    def payment(self,sample,negative=False):
        p=self.new_page()
        email=self.register_api(p)
        self.login_api(p,email)
        order,variant,before=self.create_order(p)
        methods=self.api(p,"/api/payment/test-cards")
        samples={x["id"]:x for x in methods["cards"]}
        if negative:
            p.get_by_label("Phương thức mẫu").select_option(sample)
            p.get_by_label("Số thẻ mẫu",exact=True).fill("0000000000000000")
            p.get_by_label("Ngày hết hạn",exact=True).fill(samples[sample]["expiry_date"])
            p.get_by_label("CVV mẫu",exact=True).fill(samples[sample]["cvv"])
            p.get_by_label("OTP thử nghiệm",exact=True).fill(samples[sample]["otp"])
            requests=[]
            def capture(r):
                if r.url.endswith("/api/payment/process-card"):requests.append(r.url)
            p.on("request",capture)
            p.get_by_role("button",name="Xác nhận thanh toán",exact=True).click()
            self.expect(p.get_by_role("alert").filter(has_text="Số thẻ phải khớp")).to_be_visible()
            assert not requests
            assert self.stock(variant["id"])==before-1
            p.remove_listener("request",capture)
            p.reload()
            self.pay(p,sample,samples[sample]["otp"],400,"INVALID_CVV")
            self.pay(p,sample,samples[sample]["otp"],400,"EXPIRED_CARD")
            self.pay(p,sample,"000000",400,"INVALID_OTP")
            assert self.stock(variant["id"])==before-1
            self.pay(p,"visa_declined",samples["visa_declined"]["otp"],400,"INSUFFICIENT_FUNDS")
            assert self.stock(variant["id"])==before-1
        self.pay(p,sample,samples[sample]["otp"],200)
        path="/api/customer/orders/"+str(order["order_id"])
        detail=self.api(p,path)
        assert detail["order"]["status"]=="PAID" and detail["payment"] is None
        assert self.stock(variant["id"])==before-1
        storage=p.evaluate("JSON.stringify(Object.fromEntries(Object.entries(localStorage)))")
        assert samples[sample]["otp"] not in storage and order["transaction_code"] not in storage and "csrf" not in storage.lower()
        assert samples[sample].get("card_number",samples[sample].get("phone","not-present")) not in storage
        p.reload()
        self.expect(p.get_by_text("Trạng thái: PAID",exact=True)).to_be_visible()
        self.expect(p.get_by_role("button",name="Xác nhận thanh toán",exact=True)).to_have_count(0)
        assert self.api(p,path)["payment"] is None

    def management_user(self,p,role):
        email=self.register_api(p)
        with closing(sqlite3.connect(self.db)) as conn:
            conn.execute("UPDATE users SET role=? WHERE email=?",(role,email))
            conn.commit()
        self.login_api(p,email)
        assert self.api(p,"/api/auth/me")["user"]["role"]==role

    def admin_dashboard_system(self):
        p=self.new_page()
        self.management_user(p,"ADMIN")
        self.goto(p,"/admin/dashboard")
        self.expect(p.get_by_role("heading",name="Dashboard quản trị",exact=True)).to_be_visible()
        stats=self.api(p,"/api/admin/dashboard/summary")["stats"]
        self.expect(p.locator('[data-stat="products"]')).to_have_text(str(stats["products"]))
        self.expect(p.locator('[data-stat="orders"]')).to_have_text(str(stats["orders"]))
        self.expect(p.get_by_role("heading",name="Doanh thu 7 ngày")).to_be_visible()
        self.expect(p.get_by_text("Số lượng bán theo ngày", exact=True)).to_be_visible()
        self.expect(p.get_by_text("Doanh thu theo ngày", exact=True)).to_be_visible()
        self.goto(p,"/admin/system")
        self.expect(p.get_by_role("heading",name="Cơ sở dữ liệu và trigger")).to_be_visible()
        self.expect(p.get_by_role("heading",name=re.compile("Sử dụng LLM"))).to_be_visible()
        p.once("dialog",lambda d:d.accept())
        body=self.click_response(p,"/api/admin/rag/reindex",p.get_by_role("button",name="Đồng bộ RAG",exact=True),200)
        assert body.get("data",body)["synced_count"]==stats["active_products"]
        staff=self.new_page()
        self.management_user(staff,"STAFF")
        self.goto(staff,"/admin/dashboard")
        self.expect(staff.get_by_role("heading",name="Không có quyền truy cập")).to_be_visible()
        assert staff.request.get("/api/admin/stats").status==403
        assert staff.request.post("/api/admin/rag/reindex",data={},headers={"X-CSRF-Token":self.api(staff,"/api/auth/me")["csrf_token"]}).status==403

    def addresses_coupons_and_receipts(self):
        admin = self.new_page()
        self.management_user(admin, "ADMIN")
        self.goto(admin, "/manage/coupons")
        admin.get_by_label("Mã coupon", exact=True).fill("E2E-COUPON")
        admin.get_by_label("Mức giảm (%)", exact=True).fill("10")
        self.click_response(admin, "/api/admin/coupons", admin.get_by_role("button", name="Lưu coupon"), 201)
        self.expect(admin.get_by_role("cell", name="E2E-COUPON", exact=True)).to_be_visible()

        staff = self.new_page()
        self.management_user(staff, "STAFF")
        _, variant = self.product(staff)
        before = self.stock(variant["id"])
        self.goto(staff, "/manage/stock-receipts")
        staff.get_by_label("Số phiếu", exact=True).fill("PN-E2E")
        staff.get_by_label("SKU", exact=True).fill(variant["sku"])
        staff.get_by_label("Số lượng", exact=True).fill("2")
        self.click_response(staff, "/api/admin/stock-receipts",
                            staff.get_by_role("button", name="Ghi nhận nhập kho"), 201)
        self.expect(staff.get_by_role("cell", name="PN-E2E", exact=True)).to_be_visible()
        assert self.stock(variant["id"]) == before + 2

        customer = self.new_page()
        self.login_api(customer, self.register_api(customer))
        self.goto(customer, "/addresses")
        customer.get_by_label("Tên gợi nhớ", exact=True).fill("Nhà E2E")
        customer.get_by_label("Địa chỉ giao hàng", exact=True).fill(ADDRESS)
        self.click_response(customer, "/api/customer/addresses",
                            customer.get_by_role("button", name="Lưu địa chỉ"), 201)
        self.expect(customer.get_by_role("heading", name="Nhà E2E · Mặc định")).to_be_visible()
        product, variant = self.product(customer)
        self.add(customer, product, variant)
        self.goto(customer, "/checkout")
        self.expect(customer.get_by_label("Địa chỉ", exact=True)).to_have_value(ADDRESS)
        customer.get_by_label("Mã coupon", exact=True).fill("E2E-COUPON")
        customer.get_by_role("checkbox").check()
        result = self.click_response(customer, "/api/customer/checkout",
                                     customer.get_by_role("button", name="Xác nhận tạo đơn"), 201)
        order = result.get("data", result)
        subtotal = round(product["discount_price"] if product["discount_price"] is not None else product["price"])
        assert order["coupon_code"] == "E2E-COUPON"
        assert order["discount"] == subtotal // 10
        assert order["total_amount"] == subtotal - order["discount"]
        self.expect(customer.get_by_text(re.compile("Coupon E2E-COUPON"))).to_be_visible()

    def admin_catalog_inventory(self):
        p=self.new_page()
        self.management_user(p,"ADMIN")
        self.goto(p,"/manage/products")
        p.get_by_role("button",name="Thêm sản phẩm",exact=True).click()
        form=p.get_by_role("form",name="Biểu mẫu sản phẩm")
        form.get_by_label("Tên sản phẩm",exact=True).fill("E2E Admin Product")
        form.get_by_label("Slug",exact=True).fill("e2e-admin-product")
        form.get_by_label("Giá gốc",exact=True).fill("200000")
        form.get_by_label("Giá giảm",exact=True).fill("150000")
        form.get_by_label("Danh mục",exact=True).select_option("1")
        body=self.click_response(p,"/api/admin/products",form.get_by_role("button",name="Lưu sản phẩm"),201)
        pid=body.get("data",body)["product_id"]
        p.get_by_label("Tìm sản phẩm quản trị").fill("E2E Admin Product")
        row=p.get_by_role("row").filter(has_text="E2E Admin Product")
        self.expect(row).to_have_count(1)
        row.get_by_role("button",name="Sửa",exact=True).click()
        form.get_by_label("Tên sản phẩm",exact=True).fill("E2E Admin Product Updated")
        with p.expect_response(lambda r:r.url==self.base+"/api/admin/products/"+str(pid) and r.request.method=="PUT") as pending:
            form.get_by_role("button",name="Lưu sản phẩm").click()
        assert pending.value.status==200
        self.expect(row).to_contain_text("Updated")
        p.once("dialog",lambda d:d.accept())
        with p.expect_response(lambda r:r.url.endswith("/visibility") and r.request.method=="PATCH") as pending:
            row.get_by_role("button",name="Ẩn",exact=True).click()
        assert pending.value.status==200
        self.expect(row).to_contain_text("Đã ẩn")
        p.once("dialog",lambda d:d.accept())
        with p.expect_response(lambda r:r.url.endswith("/visibility") and r.request.method=="PATCH") as pending:
            row.get_by_role("button",name="Công bố",exact=True).click()
        assert pending.value.status==200
        self.expect(row).to_contain_text("Đang bán")
        row.get_by_role("link",name="Biến thể").click()
        p.get_by_label("SKU",exact=True).fill("E2E-ADMIN-SKU")
        p.get_by_label("Màu",exact=True).fill("Đen")
        p.get_by_label("Size",exact=True).fill("S")
        p.get_by_label("Tồn ban đầu",exact=True).fill("9")
        body=self.click_response(p,"/api/admin/products/"+str(pid)+"/variants",p.get_by_role("button",name="Thêm biến thể"),201)
        vid=body.get("data",body)["variant_id"]
        self.expect(p.get_by_text("Tồn hiện tại: 9",exact=True)).to_be_visible()
        staff=self.new_page()
        self.management_user(staff,"STAFF")
        self.goto(staff,"/manage/products/"+str(pid)+"/variants")
        self.expect(staff.get_by_role("heading",name="SKU và tồn kho")).to_be_visible()
        self.expect(staff.get_by_role("button",name="Thêm biến thể")).to_have_count(0)
        staff.get_by_label("Tồn kho E2E-ADMIN-SKU",exact=True).fill("7")
        with staff.expect_response(lambda r:r.url.endswith("/stock") and r.request.method=="PATCH") as pending:
            staff.get_by_role("button",name="Lưu tồn kho").click()
        assert pending.value.status==200
        self.expect(staff.get_by_text("Tồn hiện tại: 7",exact=True)).to_be_visible()
        assert self.stock(vid)==7
        csrf=self.api(staff,"/api/auth/me")["csrf_token"]
        assert staff.request.post("/api/admin/products",data={},headers={"X-CSRF-Token":csrf}).status==403
        assert staff.request.post("/api/admin/products/"+str(pid)+"/variants",data={},headers={"X-CSRF-Token":csrf}).status==403
        self.page=p
        self.goto(p,"/manage/products")
        p.get_by_label("Tìm sản phẩm quản trị").fill("E2E Admin Product Updated")
        p.once("dialog",lambda d:d.accept())
        with p.expect_response(lambda r:r.url==self.base+"/api/admin/products/"+str(pid) and r.request.method=="DELETE") as pending:
            p.get_by_role("row").filter(has_text="E2E Admin Product Updated").get_by_role("button",name="Xóa / lưu trữ").click()
        assert pending.value.status==200
        # Variant inventory logs may require archiving; check actual outcome.
        data=pending.value.json()
        archived=data.get("data",data)["archived"]
        if archived:self.expect(p.get_by_role("row").filter(has_text="E2E Admin Product Updated")).to_contain_text("Đã ẩn")
        else:self.expect(p.get_by_role("row").filter(has_text="E2E Admin Product Updated")).to_have_count(0)

    def staff_order_management(self):
        customer=self.new_page()
        self.login_api(customer,self.register_api(customer))
        order,variant,before=self.create_order(customer)
        methods=self.api(customer,"/api/payment/test-cards")
        visa=next(x for x in methods["cards"] if x["id"]=="visa_success")
        self.pay(customer,"visa_success",visa["otp"],200)
        p=self.new_page()
        self.management_user(p,"STAFF")
        self.goto(p,"/manage/orders")
        p.get_by_label("Lọc trạng thái").select_option("PAID")
        row=p.get_by_role("row").filter(has_text=order["order_code"])
        row.get_by_role("link",name="Chi tiết").click()
        self.expect(p.get_by_text("Trạng thái: PAID",exact=True)).to_be_visible()
        select=p.get_by_label("Trạng thái tiếp theo")
        select.select_option("SHIPPING")
        p.once("dialog",lambda d:d.accept())
        with p.expect_response(lambda r:r.url.endswith("/status") and r.request.method=="PATCH") as pending:
            p.get_by_role("button",name="Cập nhật trạng thái").click()
        assert pending.value.status==200
        self.expect(p.get_by_text("Trạng thái: SHIPPING",exact=True)).to_be_visible()
        select.select_option("DELIVERED")
        p.once("dialog",lambda d:d.accept())
        with p.expect_response(lambda r:r.url.endswith("/status") and r.request.method=="PATCH") as pending:
            p.get_by_role("button",name="Cập nhật trạng thái").click()
        assert pending.value.status==200
        self.expect(p.get_by_text("Trạng thái: DELIVERED",exact=True)).to_be_visible()
        self.expect(p.get_by_role("button",name="Cập nhật trạng thái")).to_have_count(0)
        assert self.api(customer,"/api/customer/orders/"+str(order["order_id"]))["order"]["status"]=="DELIVERED"
        assert self.stock(variant["id"])==before-1
        assert customer.request.get("/api/admin/orders").status==403
        self.goto(customer,"/manage/orders")
        self.expect(customer.get_by_role("heading",name="Không có quyền truy cập")).to_be_visible()

    def responsive_smoke(self):
        p=self.new_page()
        p.set_viewport_size({"width":390,"height":844})
        for path,selector in [
            ("/catalog","Sản phẩm AURA"),
            ("/login","Chào mừng đến AURA FASHION"),
        ]:
            self.goto(p,path)
            self.expect(p.get_by_role("heading",name=selector,exact=True)).to_be_visible()
            assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth+1"),path
        self.goto(p,"/product/1")
        self.expect(p.get_by_role("heading",name="Chọn biến thể")).to_be_visible()
        assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth+1"),"product"
        self.goto(p,"/stylist")
        self.expect(p.get_by_role("textbox",name="Tin nhắn")).to_be_visible()
        assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth+1"),"stylist"
        self.management_user(p,"ADMIN")
        # API login changes cookies, but an already mounted React auth context
        # must re-read the authoritative session before protected navigation.
        p.reload()
        self.goto(p,"/admin/dashboard")
        self.expect(p.get_by_role("heading",name="Dashboard quản trị",exact=True)).to_be_visible()
        self.expect(p.locator('[data-stat="products"]')).to_be_visible()
        assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth+1"),"dashboard"

    def stylist_demo_context(self):
        p=self.new_page()
        self.goto(p,"/stylist")
        with p.expect_response(lambda r:r.url.endswith("/api/ai/chat") and r.request.method=="POST") as pending:
            p.get_by_role("button",name="Ngữ cảnh nhiều lượt",exact=True).click()
        response=pending.value
        assert response.ok
        assert response.request.post_data_json["reset_context"] is True
        answer=response.json()["data"]["answer"]
        assert "nam hay nữ" in answer
        self.expect(p.get_by_text(answer,exact=True)).to_be_visible()
        with p.expect_response(lambda r:r.url.endswith("/api/ai/chat") and r.request.method=="POST") as pending:
            p.get_by_role("button",name="Bước 2: Mua cho nam",exact=True).click()
        response=pending.value
        assert response.ok
        sent=response.request.post_data_json
        assert sent["reset_context"] is False and len(sent["conversation_history"])==2
        data=response.json()["data"]
        assert data["rag_trace"]["intent"]=="SIZE_ADVICE" and "chiều cao" in data["answer"]
        self.expect(p.get_by_text(data["answer"],exact=True)).to_be_visible()
        with p.expect_response(lambda r:r.url.endswith("/api/ai/chat") and r.request.method=="POST") as pending:
            p.get_by_role("button",name="Bước 3: Cao 190 cm",exact=True).click()
        response=pending.value
        assert response.ok and len(response.request.post_data_json["conversation_history"])==4
        data=response.json()["data"]
        assert data["rag_trace"]["intent"]=="SIZE_ADVICE" and "6XL" in data["answer"]
        assert not data["recommended_products"]
        self.expect(p.get_by_text(data["answer"],exact=True)).to_be_visible()
        with p.expect_response(lambda r:r.url.endswith("/api/ai/chat") and r.request.method=="POST") as pending:
            p.get_by_role("button",name="Chính sách",exact=True).click()
        response=pending.value
        assert response.ok and response.request.post_data_json["conversation_history"]==[]
        assert response.request.post_data_json["reset_context"] is True
        self.expect(p.get_by_text(response.json()["data"]["answer"],exact=True)).to_be_visible()
        self.expect(p.get_by_text("Mua cho nam",exact=True)).to_have_count(0)

    def customer_reviews(self):
        p=self.new_page()
        product,_=self.product(p)
        pid=product["id"]
        path="/api/products/"+str(pid)+"/review"
        self.goto(p,"/product/"+str(pid))
        self.expect(p.get_by_text("0/5 · 0 đánh giá",exact=True)).to_be_visible()
        assert p.request.put(path,data={"rating":5,"comment":"anon"}).status==401
        self.login_api(p,self.register_api(p))
        p.reload()
        p.get_by_label("Số sao",exact=True).select_option("4")
        p.get_by_label("Nhận xét",exact=True).fill("E2E review")
        with p.expect_response(lambda r:r.url==self.base+path and r.request.method=="PUT") as response:
            p.get_by_role("button",name="Lưu đánh giá").click()
        assert response.value.status==200
        self.expect(p.get_by_text("4/5 · 1 đánh giá",exact=True)).to_be_visible()
        p.reload()
        self.expect(p.get_by_label("Nhận xét",exact=True)).to_have_value("E2E review")
        assert self.api(p,"/api/products/"+str(pid)+"/reviews")["own_review"]=={"rating":4,"comment":"E2E review"}
        p.get_by_label("Số sao",exact=True).select_option("5")
        p.get_by_label("Nhận xét",exact=True).fill("E2E updated")
        with p.expect_response(lambda r:r.url==self.base+path and r.request.method=="PUT") as response:
            p.get_by_role("button",name="Lưu đánh giá").click()
        assert response.value.status==200
        self.expect(p.get_by_text("5/5 · 1 đánh giá",exact=True)).to_be_visible()
        other=self.new_page()
        self.login_api(other,self.register_api(other))
        assert other.request.delete(path).status==403
        csrf=self.api(other,"/api/auth/me")["csrf_token"]
        assert other.request.delete(path,headers={"X-CSRF-Token":csrf}).status==200
        assert self.api(p,"/api/products/"+str(pid)+"/reviews")["summary"]["review_count"]==1
        self.page=p
        p.once("dialog",lambda d:d.accept())
        with p.expect_response(lambda r:r.url==self.base+path and r.request.method=="DELETE") as response:
            p.get_by_role("button",name="Xóa đánh giá").click()
        assert response.value.status==200
        self.expect(p.get_by_text("0/5 · 0 đánh giá",exact=True)).to_be_visible()

    def customer_favorites(self):
        p=self.new_page()
        product,_=self.product(p)
        pid=product["id"]
        path="/api/customer/favorites/"+str(pid)
        self.goto(p,"/product/"+str(pid))
        p.get_by_role("link",name="Đăng nhập để yêu thích").click()
        self.expect(p).to_have_url(re.compile(r"#/login\?next="))
        email=self.register_api(p)
        self.login_form(p,email,PASSWORD,200)
        self.expect(p).to_have_url(re.compile(r"#/product/"+str(pid)+r"$"))
        add=p.get_by_role("button",name="Thêm vào yêu thích",exact=True)
        remove=p.get_by_role("button",name="Bỏ yêu thích",exact=True)
        self.expect(add).to_be_visible()
        assert p.request.put(path).status==403
        assert self.api(p,"/api/customer/favorites")["products"]==[]
        with p.expect_response(lambda r:r.url==self.base+path and r.request.method=="PUT") as pending:
            add.click()
        assert pending.value.status==200
        assert pending.value.request.headers.get("x-csrf-token")
        self.expect(remove).to_have_attribute("aria-pressed","true")
        me=self.api(p,"/api/auth/me")
        uid=me["user"]["id"]
        csrf=me["csrf_token"]
        assert p.request.put(path,headers={"X-CSRF-Token":csrf}).status==200
        assert p.request.put("/api/customer/favorites/2147483647",headers={"X-CSRF-Token":csrf}).status==404
        with closing(sqlite3.connect(self.db)) as conn:
            assert conn.execute("SELECT COUNT(*) FROM product_favorites WHERE user_id=? AND product_id=?",(uid,pid)).fetchone()[0]==1
        p.get_by_role("link",name="Sản phẩm yêu thích",exact=True).click()
        self.expect(p.get_by_text("1 sản phẩm yêu thích",exact=True)).to_be_visible()
        card=p.locator('section[aria-label="Danh sách yêu thích"] article')
        self.expect(card).to_have_count(1)
        self.expect(card.get_by_role("heading",name=product["name"],exact=True)).to_be_visible()
        price=round(product["discount_price"] if product["discount_price"] is not None else product["price"])
        self.expect(card).to_contain_text(f"{price:,}".replace(",","."))
        p.reload()
        self.expect(card).to_have_count(1)
        # A second customer cannot list or remove this account's favorite.
        other=self.new_page()
        assert other.request.get("/api/customer/favorites").status==401
        assert other.request.delete(path).status==401
        self.login_api(other,self.register_api(other))
        self.goto(other,"/wishlist")
        self.expect(other.get_by_text("Bạn chưa có sản phẩm yêu thích.",exact=True)).to_be_visible()
        other_csrf=self.api(other,"/api/auth/me")["csrf_token"]
        assert other.request.delete(path,headers={"X-CSRF-Token":other_csrf}).status==200
        assert len(self.api(p,"/api/customer/favorites")["products"])==1
        self.page=p
        self.goto(p,"/account")
        self.click_response(p,"/api/auth/logout",p.get_by_role("button",name="Đăng xuất",exact=True),200)
        self.goto(p,"/wishlist")
        self.expect(p).to_have_url(re.compile(r"#/login\?next="))
        self.login_form(p,email,PASSWORD,200)
        self.expect(p).to_have_url(re.compile(r"#/wishlist$"))
        self.expect(card).to_have_count(1)
        storage=p.evaluate("JSON.stringify(Object.fromEntries(Object.entries(localStorage)))")
        assert "favorite" not in storage.lower() and "wishlist" not in storage.lower() and email not in storage
        with p.expect_response(lambda r:r.url==self.base+path and r.request.method=="DELETE") as pending:
            card.get_by_role("button",name="Bỏ yêu thích").click()
        assert pending.value.status==200
        self.expect(p.get_by_text("Bạn chưa có sản phẩm yêu thích.",exact=True)).to_be_visible()
        assert self.api(p,"/api/customer/favorites")["products"]==[]
        with closing(sqlite3.connect(self.db)) as conn:
            assert conn.execute("SELECT COUNT(*) FROM product_favorites WHERE user_id=? AND product_id=?",(uid,pid)).fetchone()[0]==0
        self.goto(p,"/product/"+str(pid))
        self.expect(add).to_have_attribute("aria-pressed","false")

    def vnpay_setup_ui(self):
        p=self.new_page()
        self.login_api(p,self.register_api(p))
        order,_,_=self.create_order(p)
        section=p.get_by_role("region",name="VNPay Sandbox")
        button=section.get_by_role("button",name="Thanh toán VNPay Sandbox",exact=True)
        self.expect(button).to_be_visible()
        self.expect(button).to_be_disabled()
        self.expect(section.get_by_text("APP_ENV=development",exact=False)).to_be_visible()
        self.expect(p.get_by_role("button",name=re.compile("MoMo|ZaloPay",re.I))).to_have_count(0)
        select=p.get_by_label("Phương thức mẫu")
        self.expect(select).to_be_visible()
        options=select.locator("option").all_text_contents()
        assert not any(re.search(r"ví|momo|zalopay",option,re.I) for option in options)
        path="/api/payment/gateway/"+str(order["order_id"])
        p.route("**"+path,lambda route:route.fulfill(json={"success":True,"available":["vnpay"],"gateway":None}))
        p.get_by_role("button",name="Đọc lại",exact=True).click()
        self.expect(button).to_be_enabled()

        order_path="/api/customer/orders/"+str(order["order_id"])
        detail=self.api(p,order_path)
        expected_ref="abcdef1234567890abcdef12"
        current_attempt={"provider":"vnpay","amount":order["total_amount"],"state":"UNKNOWN"}
        detail["gateway"]={"provider":"vnpay","state":"UNKNOWN"}
        p.unroute("**"+path)
        p.route("**"+order_path,lambda route:route.fulfill(json={"success":True,"data":detail}))
        p.route("**"+path,lambda route:route.fulfill(json={"success":True,"available":["vnpay"],"gateway":current_attempt}))
        p.reload()
        self.expect(section.get_by_role("button",name="Kiểm tra thanh toán")).to_be_visible()
        self.expect(section.get_by_role("button",name="Thử lại VNPay")).to_have_count(0)

        cancel_path=order_path+"/cancel"
        cancel=section.get_by_role("button",name="Hủy đơn",exact=True)
        self.expect(cancel).to_be_enabled()
        undecided="VNPay chưa xác nhận giao dịch thất bại hoặc đã hủy."
        p.route("**"+cancel_path,lambda route:route.fulfill(status=409,json={"success":False,"error":undecided}))
        p.once("dialog",lambda dialog:dialog.accept())
        cancel.click()
        self.expect(p.get_by_text(undecided,exact=True)).to_be_visible()
        self.expect(p.get_by_text("Trạng thái: PENDING_PAYMENT",exact=True)).to_be_visible()

        def confirm_cancellation(route):
            detail["order"]["status"]="CANCELLED"
            detail["payment"]=None
            detail["gateway"]["state"]="FAILED"
            current_attempt.update(state="FAILED",retry_ref=expected_ref)
            route.fulfill(json={"success":True,"order_id":order["order_id"],"new_status":"CANCELLED"})

        p.unroute("**"+cancel_path)
        p.route("**"+cancel_path,confirm_cancellation)
        p.once("dialog",lambda dialog:dialog.accept())
        cancel.click()
        self.expect(p.get_by_text("Trạng thái: CANCELLED",exact=True)).to_be_visible()
        self.expect(cancel).to_have_count(0)
        retry=section.get_by_role("button",name="Thử lại VNPay")
        self.expect(retry).to_be_enabled()
        checkout_url="https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
        p.route(checkout_url,lambda route:route.fulfill(body="VNPay fixture"))
        p.route("**"+path+"/start",lambda route:route.fulfill(json={
            "success":True,"gateway":{"provider":"vnpay","state":"OPEN","pay_url":checkout_url}
        }))
        with p.expect_request(lambda req:req.url.endswith(path+"/start")) as request:
            retry.click()
        assert request.value.post_data_json=={"provider":"vnpay","retry_ref":expected_ref}
        self.expect(p).to_have_url(checkout_url)

    def vnpay_local_auto_check(self):
        p=self.new_page()
        self.login_api(p,self.register_api(p))
        order,_,_=self.create_order(p)
        order_path="/api/customer/orders/"+str(order["order_id"])
        detail=self.api(p,order_path)
        gateway_path="/api/payment/gateway/"+str(order["order_id"])
        page_url=p.url
        checkout_url="https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
        attempt={"provider":"vnpay","amount":order["total_amount"],"state":"OPEN","pay_url":checkout_url}
        started=False
        paid=False

        def gateway(route):
            route.fulfill(json={"success":True,"available":["vnpay"],"vnpay_local":True,
                                "gateway":attempt if started else None})

        def start(route):
            nonlocal started
            started=True
            detail["gateway"]={"provider":"vnpay","state":"OPEN"}
            route.fulfill(json={"success":True,"gateway":attempt})

        def reconcile(route):
            if paid:
                detail["order"]["status"]="PAID"
                detail["payment"]=None
            route.fulfill(json={"success":True,"verified":paid})

        p.route("**"+order_path,lambda route:route.fulfill(json={"success":True,"data":detail}))
        p.route("**"+gateway_path,gateway)
        p.route("**"+gateway_path+"/start",start)
        p.route("**"+gateway_path+"/reconcile",reconcile)
        p.context.route(checkout_url,lambda route:route.fulfill(body="VNPay local fixture"))
        p.reload()
        with p.expect_popup() as popup:
            p.get_by_role("button",name="Thanh toán VNPay Sandbox",exact=True).click()
        payment=popup.value
        self.expect(payment).to_have_url(checkout_url)
        assert p.url == page_url
        assert payment.evaluate("window.opener === null")

        paid=True
        with p.expect_request(lambda req:req.url.endswith(gateway_path+"/reconcile"),timeout=30000):
            payment.close()
            p.bring_to_front()
        self.expect(p.get_by_text("Trạng thái: PAID",exact=True)).to_be_visible(timeout=10000)

    def vnpay_success_return_auto_check(self):
        p=self.new_page()
        self.login_api(p,self.register_api(p))
        order,_,_=self.create_order(p)
        order_path="/api/customer/orders/"+str(order["order_id"])
        detail=self.api(p,order_path)
        detail["gateway"]={"provider":"vnpay","state":"OPEN"}
        path="/api/payment/gateway/"+str(order["order_id"])
        attempt={"provider":"vnpay","state":"OPEN","amount":order["total_amount"],
                 "pay_url":"https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"}

        def reconcile(route):
            detail["order"]["status"]="PAID"
            detail["payment"]=None
            route.fulfill(json={"success":True,"verified":True})

        p.route("**"+order_path,lambda route:route.fulfill(json={"success":True,"data":detail}))
        p.route("**"+path,lambda route:route.fulfill(json={
            "success":True,"available":["vnpay"],"gateway":attempt,
        }))
        p.route("**"+path+"/reconcile",reconcile)
        with p.expect_request(lambda req:req.url.endswith(path+"/reconcile")):
            p.goto(p.url+"?vnpay_return=1")
            self.expect(p.get_by_role("link",name="Mở lại trang VNPay")).to_have_count(0)
        self.expect(p.get_by_text("Trạng thái: PAID",exact=True)).to_be_visible()
        self.expect(p.get_by_text("Đơn hàng đã thanh toán thành công.",exact=True)).to_be_visible()

    def checkout_navigation_resume(self):
        p=self.new_page()
        self.login_api(p,self.register_api(p))
        order,variant,before=self.create_order(p)
        self.expect(p.get_by_text("Đơn đã được lưu, bạn có thể thanh toán sau.",exact=True)).to_be_visible()
        nav=p.get_by_role("navigation",name="Điều hướng chính")
        nav.get_by_role("link",name="Sản phẩm",exact=True).click()
        self.expect(p).to_have_url(re.compile(r"#/catalog$"))
        nav.get_by_role("link",name="Giỏ hàng (0)",exact=True).click()
        pending=p.get_by_role("region",name="Đơn đang chờ thanh toán")
        card=pending.locator("article").filter(has_text=order["order_code"])
        self.expect(card).to_contain_text("Chờ thanh toán")
        self.expect(card).to_contain_text(f"{order['total_amount']:,}".replace(",","."))
        self.expect(p.get_by_text("Giỏ hàng đang trống.",exact=True)).to_be_visible()
        p.reload()
        self.expect(card).to_have_count(1)
        detail=self.api(p,"/api/customer/orders/"+str(order["order_id"]))
        assert detail["order"]["status"]=="PENDING_PAYMENT"
        assert len(detail["items"])==1 and detail["items"][0]["variant_id"]==variant["id"]
        assert self.stock(variant["id"])==before-1
        # Purchase another SKU into the browser cart without touching the old order.
        product,_=self.product(p)
        other=next(v for v in product["variants"] if v["size"]=="M")
        other_before=self.stock(other["id"])
        self.add(p,product,other)
        self.goto(p,"/cart")
        self.expect(p.get_by_role("heading",name="Giỏ hàng (1)",exact=True)).to_be_visible()
        card.get_by_role("link",name="Tiếp tục thanh toán").click()
        self.expect(p.get_by_text(re.compile(order["transaction_code"]))).to_be_visible()
        methods=self.api(p,"/api/payment/test-cards")
        visa=next(x for x in methods["cards"] if x["id"]=="visa_success")
        self.pay(p,"visa_success",visa["otp"],200)
        self.goto(p,"/cart")
        self.expect(p.get_by_role("heading",name="Giỏ hàng (1)",exact=True)).to_be_visible()
        self.expect(pending.get_by_text("Không có đơn đang chờ thanh toán.",exact=True)).to_be_visible()
        rows=p.evaluate("JSON.parse(localStorage.getItem('aura-fashion:cart-ui4'))")
        assert rows==[{"product_id":product["id"],"variant_id":other["id"],"quantity":1}]
        assert self.stock(variant["id"])==before-1
        assert self.stock(other["id"])==other_before
        listed=self.api(p,"/api/customer/orders")["orders"]
        assert len(listed)==1 and listed[0]["id"]==order["order_id"] and listed[0]["status"]=="PAID"

    def customer_order_history(self):
        p=self.new_page()
        self.goto(p,"/order")
        self.expect(p).to_have_url(re.compile(r"#/login\?next="))
        email=self.register_api(p)
        self.login_form(p,email,PASSWORD,200)
        self.expect(p).to_have_url(re.compile(r"#/order$"))
        self.expect(p.get_by_text("Bạn chưa có đơn hàng.",exact=True)).to_be_visible()
        first,variant,before=self.create_order(p)
        methods=self.api(p,"/api/payment/test-cards")
        visa=next(x for x in methods["cards"] if x["id"]=="visa_success")
        self.pay(p,"visa_success",visa["otp"],200)
        second,variant,second_before=self.create_order(p)
        self.expect(p.get_by_role("link",name="Đơn hàng của tôi",exact=True)).to_be_visible()
        p.get_by_role("link",name="Đơn hàng của tôi",exact=True).click()
        self.expect(p.get_by_text("2 đơn hàng",exact=True)).to_be_visible()
        rows=p.locator('section[aria-label="Danh sách đơn hàng"] article')
        self.expect(rows).to_have_count(2)
        self.expect(rows.nth(0).get_by_role("heading",name=second["order_code"],exact=True)).to_be_visible()
        self.expect(rows.nth(1).get_by_role("heading",name=first["order_code"],exact=True)).to_be_visible()
        self.expect(rows.nth(0)).to_contain_text("PENDING_PAYMENT")
        self.expect(rows.nth(1)).to_contain_text("PAID")
        self.expect(rows.nth(0)).to_contain_text(f"{second['total_amount']:,}".replace(",","."))
        listed=self.api(p,"/api/customer/orders")["orders"]
        assert [o["id"] for o in listed]==[second["order_id"],first["order_id"]]
        p.reload()
        self.expect(rows).to_have_count(2)
        rows.nth(0).get_by_role("link",name="Xem đơn, thanh toán hoặc hủy").click()
        self.expect(p.get_by_text("Trạng thái: PENDING_PAYMENT",exact=True)).to_be_visible()
        self.expect(p.get_by_text(re.compile(second["transaction_code"]))).to_be_visible()
        p.once("dialog",lambda d:d.accept())
        self.click_response(p,"/api/customer/orders/"+str(second["order_id"])+"/cancel",p.get_by_role("button",name="Hủy đơn chờ thanh toán"),200)
        self.expect(p.get_by_text("Trạng thái: CANCELLED",exact=True)).to_be_visible()
        assert self.stock(variant["id"])==second_before
        self.assert_history(p,second["order_id"],"CANCELLED")
        p.get_by_role("link",name="Đơn hàng của tôi",exact=True).click()
        self.expect(rows.nth(0)).to_contain_text("CANCELLED")
        self.expect(rows.nth(1)).to_contain_text("PAID")
        other=self.new_page()
        self.login_api(other,self.register_api(other))
        self.goto(other,"/order")
        self.expect(other.get_by_text("Bạn chưa có đơn hàng.",exact=True)).to_be_visible()
        assert self.api(other,"/api/customer/orders")["orders"]==[]
        assert other.request.get("/api/customer/orders/"+str(first["order_id"])).status==404
        self.page=p

    def assert_history(self,p,order_id,status):
        data=self.api(p,"/api/customer/orders/"+str(order_id))
        assert data["order"]["status"]==status
        assert any(h["new_status"]==status for h in data["history"])
        self.expect(p.get_by_role("heading",name="Lịch sử trạng thái")).to_be_visible()
        self.expect(p.get_by_text(re.compile("→ "+status+r"$")).first).to_be_visible()

    def cancel_and_owner(self):
        p=self.new_page()
        self.login_api(p,self.register_api(p))
        order,variant,before=self.create_order(p)
        path="/api/customer/orders/"+str(order["order_id"])
        other=self.new_page()
        self.login_api(other,self.register_api(other))
        assert other.request.get(path).status==404
        self.goto(other,"/order/"+str(order["order_id"]))
        self.expect(other.get_by_role("alert")).to_contain_text("Không tìm thấy")
        self.expect(other.get_by_role("button",name="Xác nhận thanh toán",exact=True)).to_have_count(0)
        self.page=p
        p.once("dialog",lambda d:d.accept())
        self.click_response(p,path+"/cancel",p.get_by_role("button",name="Hủy đơn chờ thanh toán"),200)
        self.expect(p.get_by_text("Trạng thái: CANCELLED",exact=True)).to_be_visible()
        assert self.stock(variant["id"])==before
        detail=self.api(p,path)
        assert detail["payment"] is None
        csrf=self.api(p,"/api/auth/me")["csrf_token"]
        assert p.request.post(path+"/cancel",data={},headers={"X-CSRF-Token":csrf}).status==409
        assert self.stock(variant["id"])==before

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--headed",action="store_true",help="Show Chromium while testing")
    parser.add_argument("--report-root",type=Path,default=REPORT_ROOT,help="Parent directory for unique E2E reports")
    args=parser.parse_args()
    from playwright.sync_api import sync_playwright, expect
    marker=uuid4().hex
    artifacts=args.report_root.resolve()/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")+"-"+marker[:8])
    artifacts.mkdir(parents=True)
    results=[]
    expected_cases=0
    runner_errors=[]
    backend=frontend=None
    started=time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="aura-e2e-") as temp:
            db=Path(temp)/"aura-e2e-marker.sqlite"
            env=test_env(db,marker)
            port_free(5500);port_free(5517)
            node=shutil.which("node")
            if not node: raise RuntimeError("Node.js not found")
            vite=FRONTEND/"node_modules/vite/bin/vite.js"
            if not vite.is_file(): raise RuntimeError("Run npm ci in frontend-ecommerce first")
            with (artifacts/"build.log").open("w",encoding="utf-8") as log:
                subprocess.run([node,str(vite),"build"],cwd=FRONTEND,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
            with (artifacts/"flask.log").open("w",encoding="utf-8") as backlog,(artifacts/"vite.log").open("w",encoding="utf-8") as frontlog:
                try:
                    backend=subprocess.Popen([sys.executable,"-c",SERVER],cwd=ROOT,env=env,stdout=backlog,stderr=subprocess.STDOUT)
                    wait_ready("http://127.0.0.1:5500/api/e2e-ready",backend,lambda d:d.get("marker")==marker)
                    frontend=subprocess.Popen([node,str(vite),"preview","--host","127.0.0.1","--port","5517","--strictPort"],cwd=FRONTEND,env=env,stdout=frontlog,stderr=subprocess.STDOUT)
                    base="http://127.0.0.1:5517"
                    wait_ready(base+"/api/e2e-ready",frontend,lambda d:d.get("marker")==marker)
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch(headless=not args.headed)
                        try:
                            suite=Suite(browser,expect,db,base,artifacts)
                            results=suite.results
                            cases = [
                                ("catalog_stylist",suite.catalog_stylist),
                                ("authentication",suite.auth),
                                ("customer_profile",suite.customer_profile),
                                ("cart",suite.cart),
                                ("credit_otp_decline_success",lambda:suite.payment("visa_success",True)),
                                ("atm_success",lambda:suite.payment("napas_ncb_success")),
                                ("owner_cancel_restore",suite.cancel_and_owner),
                                ("customer_order_history",suite.customer_order_history),
                                ("checkout_navigation_resume",suite.checkout_navigation_resume),
                                ("vnpay_setup_ui",suite.vnpay_setup_ui),
                                ("vnpay_local_auto_check",suite.vnpay_local_auto_check),
                                ("vnpay_success_return_auto_check",suite.vnpay_success_return_auto_check),
                                ("customer_favorites",suite.customer_favorites),
                                ("customer_reviews",suite.customer_reviews),
                                ("admin_dashboard_system",suite.admin_dashboard_system),
                                ("staff_order_management",suite.staff_order_management),
                                ("admin_catalog_inventory",suite.admin_catalog_inventory),
                                ("responsive_smoke",suite.responsive_smoke),
                                ("stylist_demo_context",suite.stylist_demo_context),
                                ("addresses_coupons_and_receipts",suite.addresses_coupons_and_receipts),
                            ]
                            expected_cases = len(cases)
                            for name,case in cases:
                                suite.run(name,case)
                            results=suite.results
                        finally:
                            browser.close()
                finally:
                    stop(frontend);stop(backend)
    except Exception as exc:
        runner_errors.append({"name":"setup_or_runner","status":"FAIL","error":str(exc),"traceback":traceback.format_exc()})
        print(f"RUNNER ERROR: {type(exc).__name__}: {exc}",flush=True)
    try:
        commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True,timeout=5).strip()
    except (OSError,subprocess.SubprocessError):
        commit=None
    report={"protocol":"aura-browser-e2e-v1","git_commit":commit,"headed":args.headed,"utc":datetime.now(timezone.utc).isoformat(),
            "mode":"rules","official_gateway_transport":"frontend configuration fixture, no network","database":"fresh temporary seeded catalog","seconds":round(time.monotonic()-started,3),
            "passed":sum(r["status"]=="PASS" for r in results),"failed":sum(r["status"]=="FAIL" for r in results),
            "cases":results,"runner_errors":runner_errors}
    (artifacts/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"\nE2E: {report['passed']} passed, {report['failed']} failed, {len(runner_errors)} runner errors; report: {artifacts/'report.json'}",flush=True)
    return 0 if expected_cases > 0 and report["passed"] == expected_cases and not runner_errors else 1

if __name__=="__main__":
    sys.exit(main())
