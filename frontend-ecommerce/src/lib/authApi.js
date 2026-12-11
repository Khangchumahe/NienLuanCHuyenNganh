// Authentication is authoritative only on the Flask session, never localStorage.
export class AuthError extends Error {
  constructor(message, status = 0) { super(message); this.name = 'AuthError'; this.status = status; }
}
export function normalizeSession(data) {
  const u = data?.user;
  if (!u || !Number.isSafeInteger(u.id) || u.id <= 0 ||
      typeof u.full_name !== 'string' || !u.full_name.trim() ||
      typeof u.email !== 'string' || !u.email.trim() ||
      !['CUSTOMER','ADMIN','STAFF'].includes(u.role) ||
      typeof data.csrf_token !== 'string' || !data.csrf_token.trim()) {
    throw new AuthError('Phản hồi phiên đăng nhập không hợp lệ.');
  }
  return { user: { id: u.id, name: u.full_name, email: u.email, phone: typeof u.phone === 'string' ? u.phone : '', role: u.role }, csrfToken: data.csrf_token };
}
async function request(path, { body, csrfToken, fetcher = fetch, signal, method } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (csrfToken) headers['X-CSRF-Token'] = csrfToken;
  let res;
  try {
    res = await fetcher(path, { method: method ?? (body === undefined ? 'GET' : 'POST'),
      credentials: 'same-origin', cache: 'no-store', headers, signal: signal ?? AbortSignal.timeout(15000),
      ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
  } catch { throw new AuthError('Không kết nối được máy chủ xác thực. Hãy kiểm tra Flask và thử lại.'); }
  let payload;
  try { payload = await res.json(); } catch { throw new AuthError('Máy chủ không trả JSON hợp lệ.', res.status); }
  if (!res.ok || payload?.success !== true) {
    const message = typeof payload?.error === 'string' ? payload.error : 'Yêu cầu xác thực không thành công.';
    throw new AuthError(message, res.status);
  }
  return payload.data ?? payload;
}
export async function readSession(options = {}) {
  try { return normalizeSession(await request('/api/auth/me', options)); }
  catch (error) { if (error instanceof AuthError && error.status === 401) return null; throw error; }
}
export async function loginSession({ email, password }, options = {}) {
  return normalizeSession(await request('/api/auth/login', { ...options, body: { email: email.trim(), password } }));
}
export async function registerAccount({ email, password, name, phone }, options = {}) {
  await request('/api/auth/register', { ...options, body: { email: email.trim(), password, full_name: name.trim(), ...(phone?.trim() ? { phone: phone.trim() } : {}) } });
}
export async function logoutSession(csrfToken, options = {}) {
  if (typeof csrfToken !== 'string' || !csrfToken.trim()) throw new AuthError('Thiếu CSRF token. Hãy kiểm tra lại phiên đăng nhập.');
  try { await request('/api/auth/logout', { ...options, csrfToken, body: {} }); }
  catch (error) { if (!(error instanceof AuthError && error.status === 401)) throw error; }
}
export function profileBody({name, phone}) {
  if (typeof name !== 'string' || typeof phone !== 'string') throw new AuthError('Họ tên và điện thoại phải là văn bản.');
  const full_name = name.trim(), cleanPhone = phone.trim();
  // Match customer_update_profile: Unicode code points, name 1..120, phone 0..30.
  if (Array.from(full_name).length < 1 || Array.from(full_name).length > 120 || Array.from(cleanPhone).length > 30) {
    throw new AuthError('Họ tên từ 1 đến 120 ký tự, điện thoại tối đa 30 ký tự.');
  }
  return {full_name, phone:cleanPhone};
}
export async function updateCustomerProfile(values, csrfToken, options = {}) {
  if (typeof csrfToken !== 'string' || !csrfToken.trim()) throw new AuthError('Thiếu CSRF token. Hãy kiểm tra lại phiên.');
  const body=profileBody(values);
  await request('/api/customer/profile', {...options, method:'PATCH', body, csrfToken});
}
export function safeNext(value) {
  return (['/account','/profile','/addresses','/cart','/checkout','/order','/wishlist','/stylist','/catalog','/admin/dashboard','/admin/system','/manage/products','/manage/orders','/manage/coupons','/manage/stock-receipts','/'].includes(value)||(typeof value==='string'&&(/^\/(?:order|product|manage\/orders)\/[1-9]\d*$/.test(value)||/^\/manage\/products\/[1-9]\d*\/variants$/.test(value)))) ? value : '/account';
}
