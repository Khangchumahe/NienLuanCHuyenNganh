import { Check, Truck } from 'lucide-react';
import { Link } from '../lib/router';
import { useStore } from '../context/StoreContext';
import { VAT_RATE, money, priceOrder } from '../lib/pricing';
import ProductImage from '../components/ProductImage';
import { Breadcrumb } from '../components/ui';

// Đơn mẫu để xem giao diện khi chưa đặt đơn nào
const DEMO = {
  id: 'AUR-849204-VN',
  lines: [
    { key: 'a', id: 'double-breasted-blazer', size: 38, color: 'noir', qty: 1 },
    { key: 'b', id: 'pleated-silk-pant', size: 38, color: 'olive', qty: 1 },
  ],
  rate: 0.15, tier: 3, promo: null, deliveryId: 'courier',
};

const STEPS = [
  ['01 / Đăng ký', 'Chứng nhận & thêu monogram'],
  ['02 / Kiểm định salon', 'Kiểm tra tại cửa hàng TP. Hồ Chí Minh'],
  ['03 / Đang vận chuyển', 'Giao riêng buổi tối'],
  ['04 / Nhận hàng', 'Bàn giao tận nơi & thử đồ'],
];

export default function OrderPage({ params }) {
  const { orders } = useStore();
  const order = orders.find((o) => o.id === params.id) ?? (params.id ? null : orders[0]) ?? DEMO;
  if (!order) return <div className="shell py-24 text-center"><p className="display text-4xl">Không tìm thấy đơn hàng</p><Link to="/catalog" className="btn-primary mt-8">Quay lại danh mục</Link></div>;

  const p = priceOrder(order.lines, order);
  return (
    <div className="shell pt-7">
      <Breadcrumb items={[{ label: 'Bộ sưu tập', to: '/' }, { label: 'Theo dõi đơn hàng' }]} />
      <header className="mb-8 mt-4">
        <p className="eyebrow">Đơn hàng AURA FASHION đã được chứng nhận • Biên nhận #{order.id}</p>
        <h1 className="display mt-2 text-5xl leading-tight">Cảm ơn bạn. Kiện hàng may đo của bạn đã được xác lập.</h1>
      </header>

      <section className="card mb-6 p-8">
        <p className="eyebrow mb-6 flex items-center gap-2"><Truck className="size-4" /> Đang ở giai đoạn III/IV • Vận chuyển tận tay riêng</p>
        <ol className="grid grid-cols-4 gap-4">
          {STEPS.map(([t, d], i) => (
            <li key={t} className={`rounded-lg p-4 ${i < 3 ? 'bg-stone-900 text-stone-50' : 'bg-stone-100'}`}>
              <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide">{i < 2 && <Check className="size-3.5" />}{t}</p>
              <p className="mt-2 text-sm">{d}</p>
            </li>
          ))}
        </ol>
      </section>

      <div className="grid grid-cols-[1fr_22rem] items-start gap-6">
        <section className="card divide-y divide-stone-100">
          {p.items.map((it) => (
            <article key={it.key} className="flex gap-5 p-5">
              <Link to={`/product/${it.id}`} className="h-28 w-24 shrink-0 overflow-hidden rounded-lg"><ProductImage product={it.product} color={it.color} label={false} /></Link>
              <div className="flex-1"><p className="text-lg">{it.product.name}</p><p className="mt-1 text-xs text-zinc-700">SL {it.qty}</p></div>
              <p className="display text-xl">{money(it.lineTotal)}</p>
            </article>
          ))}
        </section>
        <aside className="card p-6">
          <h2 className="eyebrow-ink mb-4">Sổ đơn hàng</h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between"><dt>Tạm tính</dt><dd>{money(p.subtotal, { cents: true })}</dd></div>
            {p.privilege > 0 && <div className="flex justify-between"><dt>Đặc quyền</dt><dd>− {money(p.privilege, { cents: true })}</dd></div>}
            <div className="flex justify-between"><dt>VAT {VAT_RATE * 100}%</dt><dd>{money(p.vat, { cents: true })}</dd></div>
            <div className="flex justify-between border-t border-stone-200 pt-3 text-base font-semibold"><dt>Tổng cộng</dt><dd>{money(p.total, { cents: true })}</dd></div>
          </dl>
          <Link to="/stylist" className="btn-outline mt-6 w-full">Nhắn tin cho salon</Link>
        </aside>
      </div>
    </div>
  );
}
