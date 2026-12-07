// Match validate_checkout and sp_create_order_and_deduct_stock.
// Storage is only a browser shopping list, not a reservation or account record.
export const MAX_LINES = 30;
export const MAX_QUANTITY = 20;
export const CART_KEY = 'aura-fashion:cart-ui4';
const positive = n => Number.isSafeInteger(n) && n > 0;
export function sanitizeCart(value) {
  if (!Array.isArray(value)) return [];
  const rows = [];
  const seen = new Set();
  for (const line of value) {
    if (rows.length >= MAX_LINES) break;
    if (!line || !positive(line.product_id) || !positive(line.variant_id) ||
        !positive(line.quantity) || line.quantity > MAX_QUANTITY || seen.has(line.variant_id)) continue;
    seen.add(line.variant_id);
    rows.push({product_id:line.product_id, variant_id:line.variant_id, quantity:line.quantity});
  }
  return rows;
}
export function unitPrice(value) {
  // Python int(round(price)) uses ties-to-even; do not use Math.round at .5.
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0 || value > Number.MAX_SAFE_INTEGER) return null;
  const floor = Math.floor(value);
  return value - floor === 0.5 ? floor + (floor % 2) : Math.round(value);
}
export function maxQuantity(variant) {
  return Number.isSafeInteger(variant?.stock) && variant.stock >= 0 ? Math.min(variant.stock, MAX_QUANTITY) : 0;
}
function checkProduct(product, variantId) {
  if (!positive(product?.id) || !Array.isArray(product.variants) || product.published === false) throw Error('Sản phẩm không còn bán.');
  const variant = product.variants.find(v => v.id === variantId);
  if (!variant || !positive(variant.id)) throw Error('Biến thể không còn tồn tại.');
  if (unitPrice(product.price) === null) throw Error('Chưa xác nhận giá sản phẩm.');
  return variant;
}
export function setCartQuantity(lines, product, variantId, quantity) {
  const variant = checkProduct(product, variantId);
  if (!positive(quantity) || quantity > MAX_QUANTITY) throw Error('Số lượng phải từ 1 đến 20.');
  if (quantity > maxQuantity(variant)) throw Error('Số lượng vượt tồn kho hiện có hoặc tồn kho chưa xác nhận.');
  const existing = lines.find(l => l.variant_id === variantId);
  if (existing && existing.product_id !== product.id) throw Error('Mã biến thể không khớp sản phẩm. Hãy xóa dòng cũ.');
  if (!existing && lines.length >= MAX_LINES) throw Error('Giỏ hàng tối đa 30 dòng.');
  const next = {product_id:product.id, variant_id:variantId, quantity};
  return existing ? lines.map(l => l.variant_id === variantId ? next : l) : [...lines, next];
}
export function addCartItem(lines, product, variantId, quantity = 1) {
  if (!positive(quantity)) throw Error('Số lượng phải là số nguyên dương.');
  const existing = lines.find(l => l.variant_id === variantId);
  return setCartQuantity(lines, product, variantId, (existing?.quantity ?? 0) + quantity);
}
export function quoteCart(lines, products) {
  const byId = new Map(products.map(p=>[p.id,p]));
  let total = 0;
  let valid = true;
  const items = lines.map(line => {
    const product = byId.get(line.product_id);
    const variant = product?.variants?.find(v=>v.id===line.variant_id);
    const price = unitPrice(product?.price);
    const subtotal = price === null ? null : price * line.quantity;
    let issue = '';
    if (!product || product.published === false || !variant) issue = 'Sản phẩm hoặc biến thể không còn bán.';
    else if (price === null || !Number.isSafeInteger(subtotal)) issue = 'Chưa xác nhận giá.';
    else if (!Number.isSafeInteger(variant.stock) || variant.stock < 0) issue = 'Chưa xác nhận tồn kho.';
    else if (line.quantity > maxQuantity(variant)) issue = 'Không đủ tồn kho cho số lượng đã chọn.';
    if (issue) valid = false;
    else total += subtotal;
    return {...line, product, variant, price, subtotal: issue ? null : subtotal, issue};
  });
  if (!Number.isSafeInteger(total)) valid = false;
  return {items, valid, total:valid ? total : null};
}
