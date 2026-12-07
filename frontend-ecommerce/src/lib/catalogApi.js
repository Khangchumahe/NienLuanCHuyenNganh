// Public catalog contract: Flask /api/products, /api/categories, /api/products/:id.
export const isProductId = value => /^(?:[1-9]\d*)$/.test(String(value)) && Number.isSafeInteger(Number(value));
export const formatVnd = value => Number.isFinite(value) ? new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(value) : 'Chưa có giá';
export function imageUrl(value) {
  if (typeof value !== 'string') return null;
  if (value.startsWith('/static/') && !value.includes('\\') && !value.includes('%') && !value.split('/').includes('..')) return value;
  try { const u = new URL(value); return u.protocol === 'https:' && u.hostname === 'images.unsplash.com' && !u.username && !u.password ? u.href : null; } catch { return null; }
}
export function catalogPath({ category = '', search = '' } = {}) {
  const q = new URLSearchParams();
  if (isProductId(category)) q.set('category_id', String(category));
  if (typeof search === 'string' && search.trim()) q.set('search', search.trim().slice(0, 150));
  return `/api/products${q.size ? `?${q}` : ''}`;
}
export function normalizeProduct(p) {
  if (!p || !isProductId(p.id) || typeof p.name !== 'string') throw new Error('Dữ liệu sản phẩm không hợp lệ.');
  const variants = (Array.isArray(p.variants) ? p.variants : []).filter(v => v && isProductId(v.id) && typeof v.sku === 'string' && typeof v.color === 'string' && typeof v.size === 'string').map(v => ({ id: Number(v.id), sku: v.sku, color: v.color, size: v.size, stock: Number.isInteger(v.stock_quantity) && v.stock_quantity >= 0 ? v.stock_quantity : null }));
  const validPrice = n => typeof n === 'number' && Number.isFinite(n) && n >= 0;
  const price = validPrice(p.discount_price) ? p.discount_price : validPrice(p.price) ? p.price : null;
  const totalStock = variants.length && variants.every(v => v.stock !== null) ? variants.reduce((sum,v)=>sum+v.stock,0) : Number.isInteger(p.total_stock) && p.total_stock >= 0 ? p.total_stock : null;
  return { id:Number(p.id), published:p.is_published === undefined ? undefined : p.is_published === true || p.is_published === 1, name:p.name, category:p.category_name || '', material:p.material || '', style:p.style || '', description:p.description || '', sizeGuide:p.size_guide || '', image:imageUrl(p.image_url), price, originalPrice:validPrice(p.price) && price !== null && p.price > price ? p.price : null, variants, totalStock };
}
export async function fetchCatalog(path, signal, fetcher = fetch) {
  const response = await fetcher(path, { credentials:'same-origin', cache:'no-store', headers:{ Accept:'application/json' }, signal });
  let payload;
  try { payload = await response.json(); } catch { throw new Error(`Backend không trả JSON (HTTP ${response.status}). Kiểm tra Flask cổng 5000.`); }
  if (!response.ok || payload.success !== true) throw new Error(payload.error || payload.message || `Backend HTTP ${response.status}`);
  const data = payload.data || payload;
  if (path === '/api/categories') {
    if (!Array.isArray(data.categories)) throw new Error('Backend thiếu danh mục.');
    return data.categories.filter(c=>c && isProductId(c.id) && typeof c.name==='string').map(c=>({id:Number(c.id),name:c.name}));
  }
  if (path.startsWith('/api/products/')) return normalizeProduct(data.product);
  if (!Array.isArray(data.products)) throw new Error('Backend thiếu danh sách sản phẩm.');
  return data.products.map(normalizeProduct);
}
