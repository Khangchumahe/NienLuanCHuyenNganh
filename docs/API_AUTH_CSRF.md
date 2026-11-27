# Đăng nhập, CSRF và CORS cho React

## Quy trình session

1. Gọi login với cookie session bật:

```js
const login = await fetch(`${API}/api/auth/login`, {
  method: 'POST',
  credentials: 'include',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ email, password }),
});
const result = await login.json();
const csrfToken = result.csrf_token;
```

2. Gửi mọi POST/PUT/PATCH/DELETE cần đăng nhập kèm `X-CSRF-Token`:

```js
await fetch(`${API}/api/customer/profile`, {
  method: 'PATCH',
  credentials: 'include',
  headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrfToken },
  body: JSON.stringify(profile),
});
```

`GET /api/auth/me` cũng trả `csrf_token` để khôi phục sau refresh. Không lưu session cookie trong JS; trình duyệt quản lý cookie `HttpOnly`. Production cần HTTPS, `FLASK_COOKIE_SECURE=1`. `FLASK_COOKIE_SAMESITE=Lax` phù hợp cùng site; cross-site cần `None` cùng HTTPS và kiểm thử kỹ.

## CORS

Đặt `CORS_ORIGINS` thành danh sách origin chính xác, phân cách dấu phẩy, ví dụ `https://shop.example.edu`. Không dùng wildcard khi bật credentials. Browser preflight phải cho `X-CSRF-Token`, `Content-Type` và các method cần dùng. Local Vite có thể dùng `http://localhost:5173`; origin lạ phải bị từ chối.

## Chatbot fallback

`POST /api/ai/chat` trả `data.degraded` và `data.mode` (`llm`, `rules`, `disabled`). React nên render `answer` dù degraded; có thể hiện badge “Chế độ cơ bản” khi `degraded === true`, và hướng khách tới kênh hỗ trợ khi `mode === 'disabled'`. Không dùng cờ này để coi giá/tồn kho là dữ liệu đã xác nhận nếu không có kết quả công cụ trong trace.

## Thanh toán

Frontend checkout nhận `checksum` và `total_amount` từ backend. Simulator đang dùng `/api/payment/simulate-callback` trong demo development; production mặc định từ chối. React không được tự tạo chữ ký. `/api/payment/process-card` dùng luồng thẻ/wallet giả lập riêng và không thay cho cổng thanh toán thật.
