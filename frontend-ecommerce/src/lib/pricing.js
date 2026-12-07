import { getProduct } from '../data/products';

export const VAT_RATE = 0.08;

export const PROMOS = {
  AURA10: { rate: 0.1, label: 'AURA10 • Ưu đãi thư mời 10%' },
};

export const DELIVERY = [
  { id: 'courier', label: 'Giao hàng tận tay buổi tối', note: 'Nội thành • Hôm nay 19:30 – 21:00', fee: 0 },
  { id: 'express', label: 'Giao nhanh toàn quốc', note: '2–3 ngày làm việc • bảo hiểm toàn bộ', fee: 1_100_000, freeFromTier: 2 },
  { id: 'salon', label: 'Nhận tại cửa hàng TP. Hồ Chí Minh', note: '142 Đồng Khởi, Quận 1 • kèm thử đồ riêng', fee: 0 },
];

export const PAYMENTS = [
  { id: 'apple', label: 'Apple Pay', note: 'Đuôi thẻ 8841' },
  { id: 'card', label: 'Aura Visa Infinite', note: 'Đuôi thẻ 0412' },
  { id: 'transfer', label: 'Chuyển khoản ngân hàng riêng', note: 'Shop sẽ xuất hóa đơn' },
];

const round2 = (n) => Math.round(n);

export function money(n) {
  return new Intl.NumberFormat('vi-VN', {
    style: 'currency',
    currency: 'VND',
    maximumFractionDigits: 0,
  }).format(Math.round(n));
}

/** Gắn thông tin sản phẩm + thành tiền cho từng dòng giỏ hàng */
export function detail(lines) {
  return lines
    .map((l) => {
      const product = getProduct(l.id);
      return product ? { ...l, product, lineTotal: product.price * l.qty } : null;
    })
    .filter(Boolean);
}

/** Một hàm duy nhất tính toàn bộ tiền → Cart và Order luôn khớp nhau */
export function priceOrder(lines, { rate = 0, tier = 0, promo = null, deliveryId = 'courier' } = {}) {
  const items = detail(lines);
  const subtotal = items.reduce((s, i) => s + i.lineTotal, 0);
  const privilege = round2(subtotal * rate);
  const promoRate = promo && PROMOS[promo] ? PROMOS[promo].rate : 0;
  const promoOff = round2((subtotal - privilege) * promoRate);
  const d = DELIVERY.find((x) => x.id === deliveryId) ?? DELIVERY[0];
  const delivery = d.freeFromTier && tier >= d.freeFromTier ? 0 : d.fee;
  const taxable = subtotal - privilege - promoOff;
  const vat = round2(taxable * VAT_RATE);
  const total = round2(taxable + vat + delivery);
  return { items, count: items.reduce((s, i) => s + i.qty, 0), subtotal, privilege, promoOff, delivery, vat, total };
}
