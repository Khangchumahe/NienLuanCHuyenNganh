import { ArrowRight, Crown, Leaf, Scissors, ShieldCheck, Sparkles, Truck } from 'lucide-react';
import { Link, navigate } from '../lib/router';
import { useStore } from '../context/StoreContext';
import { CATEGORIES, LOOKS, PRODUCTS, getProduct } from '../data/products';
import ProductCard from '../components/ProductCard';
import ProductImage from '../components/ProductImage';
import { SectionHead } from '../components/ui';

const SERVICES = [
  [Truck, 'Giao hàng tận tay miễn phí', 'Giao riêng buổi tối tại TP. Hồ Chí Minh, bảo hiểm toàn quốc.'],
  [Scissors, 'Chỉnh sửa may đo', 'Thợ may bậc thầy hoàn thiện mọi sản phẩm bạn mua.'],
  [Leaf, 'Logistics trung hòa carbon', 'Vận chuyển phát thải ròng bằng 0 từ kho TP. Hồ Chí Minh.'],
  [ShieldCheck, 'Con dấu xác thực NFC', 'Xác minh nguồn gốc sợi và chữ ký của người thợ may.'],
];

const TILES = [
  { cat: 'blazers', title: 'May đo', tone: 'double-breasted-blazer', note: 'Vai cứng cáp, canvas làm thủ công.' },
  { cat: 'cashmere', title: 'Vicuña & Cashmere', tone: 'sculpted-cashmere-turtleneck', note: 'Cashmere Mông Cổ bảy-gauge.' },
  { cat: 'bags', title: 'Đồ da', tone: 'minimalist-leather-tote', note: 'Da bê Tuscan thuộc thực vật.' },
];

const PROMPTS = ['Gợi ý áo khoác dạ tiệc', 'Phân tích độ rủ của vải', 'Phối màu với giày của tôi'];

export default function StorefrontandAI() {
  const { user } = useStore();
  const top = [...PRODUCTS].sort((a, b) => b.ai - a.ai).slice(0, 4);
  const hero = ['double-breasted-blazer', 'cocoon-wool-coat', 'sculpted-cashmere-turtleneck'].map(getProduct);

  return (
    <div>
      {/* HERO */}
      <section className="shell grid grid-cols-[1.05fr_1fr] items-center gap-14 pb-16 pt-12">
        <div>
          <span className="chip"><span className="size-2 rounded-full bg-stone-600" /> Đang trực tuyến: 14 stylist tại cửa hàng</span>
          <p className="eyebrow mt-8">Capsule N° 04 — Thu Đông 25</p>
          <h1 className="display mt-3 text-[4.5rem] leading-[1.15] xl:text-[5.25rem]">May đo cho tủ đồ đô thị</h1>
          <p className="mt-6 max-w-xl text-lg leading-7 text-zinc-700">
            Áo khoác dáng cứng, cashmere vicuña hai mặt và những món đơn sắc được tinh chỉnh, do thợ may bậc thầy và stylist AI riêng của bạn phối nên.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Link to="/catalog" className="btn-primary !px-7 !py-4">Khám phá capsule <ArrowRight className="size-4" /></Link>
            <Link to="/stylist" className="btn-outline !px-7 !py-4"><Sparkles className="size-4" /> Hỏi Elena, stylist AI</Link>
          </div>
          <dl className="mt-12 flex gap-12">
            {[[String(PRODUCTS.length), 'Sản phẩm phiên bản giới hạn'], ['4', 'Salon toàn quốc'], ['98%', 'Độ hợp phong cách AI']].map(([n, l]) => (
              <div key={l}><dt className="display text-4xl">{n}</dt><dd className="eyebrow mt-1">{l}</dd></div>
            ))}
          </dl>
        </div>

        <div className="relative grid h-[34rem] grid-cols-6 grid-rows-6 gap-4">
          <Link to={`/product/${hero[0].id}`} className="col-span-4 row-span-4 overflow-hidden rounded-xl shadow-float transition hover:-translate-y-1" aria-label={hero[0].name}><ProductImage product={hero[0]} /></Link>
          <Link to={`/product/${hero[1].id}`} className="col-span-2 col-start-5 row-span-3 row-start-2 overflow-hidden rounded-xl shadow-float transition hover:-translate-y-1" aria-label={hero[1].name}><ProductImage product={hero[1]} label={false} /></Link>
          <Link to={`/product/${hero[2].id}`} className="col-span-3 col-start-3 row-span-2 row-start-5 overflow-hidden rounded-xl shadow-float transition hover:-translate-y-1" aria-label={hero[2].name}><ProductImage product={hero[2]} label={false} /></Link>
          <div className="col-span-2 col-start-1 row-span-2 row-start-5 flex flex-col justify-end rounded-xl bg-stone-900 p-5 text-stone-50">
            <Sparkles className="mb-auto size-5" strokeWidth={1.4} />
            <p className="display text-3xl !text-stone-50">98%</p>
            <p className="text-[11px] uppercase tracking-wider text-stone-400">AI tuyển chọn phù hợp</p>
          </div>
        </div>
      </section>

      {/* SERVICES */}
      <section className="border-y border-stone-200 bg-stone-100/60" aria-label="Dịch vụ">
        <ul className="shell grid grid-cols-4 gap-8 py-8">
          {SERVICES.map(([Icon, t, d]) => (
            <li key={t} className="flex gap-4">
              <Icon className="mt-0.5 size-6 shrink-0 text-stone-600" strokeWidth={1.3} />
              <div><p className="text-sm font-semibold">{t}</p><p className="mt-1 text-xs leading-5 text-zinc-700">{d}</p></div>
            </li>
          ))}
        </ul>
      </section>

      {/* COLLECTIONS */}
      <section className="shell pt-20">
        <SectionHead eyebrow="Bộ sưu tập" title="Mua theo loại trang phục" action={<Link to="/catalog" className="btn-outline">Xem tất cả {PRODUCTS.length} sản phẩm</Link>} />
        <div className="grid grid-cols-3 gap-6">
          {TILES.map((t) => {
            const p = getProduct(t.tone);
            const n = PRODUCTS.filter((x) => x.category === t.cat).length;
            return (
              <Link key={t.cat} to={`/catalog?cat=${t.cat}`} className="group relative block aspect-[4/5] overflow-hidden rounded-xl shadow-soft">
                <div className="h-full w-full transition duration-700 group-hover:scale-105"><ProductImage product={p} label={false} /></div>
                <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-stone-900/70 to-transparent p-6 pt-24 text-stone-50">
                  <p className="text-[11px] font-semibold uppercase tracking-wider opacity-80">{n} sản phẩm</p>
                  <h3 className="display mt-1 text-3xl !text-stone-50">{t.title}</h3>
                  <p className="mt-1 flex items-center justify-between text-xs opacity-90">{t.note}<ArrowRight className="size-4 transition group-hover:translate-x-1" /></p>
                </div>
              </Link>
            );
          })}
        </div>
        <div className="mt-6 flex flex-wrap gap-2">
          {CATEGORIES.map((c) => (
            <Link key={c.id} to={`/catalog?cat=${c.id}`} className="rounded-full bg-stone-100 px-4 py-2 text-xs font-semibold uppercase tracking-wide text-zinc-700 shadow-soft transition hover:bg-stone-900 hover:text-stone-50">{c.label}</Link>
          ))}
        </div>
      </section>

      {/* FEATURED */}
      <section className="shell pt-24">
        <SectionHead eyebrow="Tuyển chọn của Elena" title="Độ hợp AI cao nhất tuần này" action={<Link to="/catalog" className="btn-outline">Mở danh mục sản phẩm</Link>} />
        <div className="grid grid-cols-4 gap-6">{top.map((p) => <ProductCard key={p.id} product={p} compact />)}</div>
      </section>

      {/* AI STYLIST */}
      <section className="shell pt-24">
        <div className="grid grid-cols-[1fr_1.1fr] items-center gap-16 overflow-hidden rounded-2xl bg-stone-900 p-14 text-stone-50">
          <div>
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-stone-400"><Sparkles className="size-4" /> Elena • Stylist AI cao cấp</p>
            <h2 className="display mt-4 text-5xl leading-[1.2] !text-stone-50">Một stylist hiểu tủ đồ của bạn</h2>
            <p className="mt-5 max-w-md text-sm leading-6 text-stone-300">Hãy mô tả một dịp, một chất liệu hoặc một dáng trang phục. Elena sẽ phối các look từ capsule, điều chỉnh theo số đo và những món đồ bạn đang có.</p>
            <div className="mt-8 flex flex-wrap gap-2">
              {PROMPTS.map((q) => (
                <button key={q} type="button" onClick={() => navigate(`/stylist?q=${encodeURIComponent(q)}`)} className="rounded-full border border-stone-600 px-4 py-2 text-xs font-medium text-stone-200 transition hover:border-stone-50 hover:bg-stone-50 hover:text-stone-900">“{q}”</button>
              ))}
            </div>
            <Link to="/stylist" className="btn-light mt-9">Bắt đầu tư vấn <ArrowRight className="size-4" /></Link>
          </div>
          <div className="space-y-4" aria-hidden="true">
            <div className="ml-auto max-w-sm rounded-2xl rounded-tr-sm bg-stone-700/60 p-4 text-sm leading-6">Tôi sẽ dự dạ hội Nhà hát Lớn Hà Nội vào cuối tháng Mười Một. Tôi cần một dáng kiến trúc bằng len xanh đêm.</div>
            <div className="max-w-md rounded-2xl rounded-tl-sm bg-stone-50 p-4 text-sm leading-6 text-stone-900">
              Với vẻ tân cổ điển của Garnier, hãy chọn khối cấu trúc sắc nét thay vì trang trí cầu kỳ. Tôi đã chọn hai dáng từ capsule Nocturne của chúng tôi.
              <div className="mt-3 grid grid-cols-2 gap-3">
                {['cape-back-column', 'asymmetric-faille-sheath'].map((id) => (
                  <div key={id} className="overflow-hidden rounded-lg"><div className="h-28"><ProductImage product={getProduct(id)} label={false} /></div></div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* RUNWAY */}
      <section className="shell pt-24">
        <SectionHead eyebrow="Việt Nam • Kho lưu trữ sàn diễn" title="Từ sàn diễn" action={<Link to="/runway" className="btn-outline">Xem mọi look</Link>} />
        <div className="grid grid-cols-3 gap-6">
          {LOOKS.slice(0, 3).map((l) => {
            const p = getProduct(l.items[0]);
            return (
              <Link key={l.id} to="/runway" className="group card flex items-center gap-5 p-4 transition hover:shadow-float">
                <div className="h-28 w-24 shrink-0 overflow-hidden rounded-lg"><ProductImage product={p} label={false} /></div>
                <div><p className="eyebrow">{l.no} • {l.collection}</p><p className="display mt-1 text-xl">{l.title}</p><p className="mt-1 flex items-center gap-1 text-xs text-zinc-700">{l.items.length} sản phẩm <ArrowRight className="size-3 transition group-hover:translate-x-1" /></p></div>
              </Link>
            );
          })}
        </div>
      </section>

      {/* PRIVILEGE */}
      <section className="shell pt-24">
        <div className="flex items-center justify-between gap-10 rounded-2xl bg-stone-200 px-14 py-12">
          <div className="max-w-2xl">
            <p className="eyebrow mb-3 flex items-center gap-2"><Crown className="size-4" /> Đặc quyền AURA FASHION</p>
            <h2 className="display text-4xl leading-tight">Ưu đãi đặc quyền đến 20%, chỉnh sửa may đo và salon riêng.</h2>
            <p className="mt-3 text-sm leading-6 text-zinc-700">Mỗi lần mua hàng đều tích điểm hướng đến bốn hạng bảo trợ.</p>
          </div>
          <Link to={user ? '/account' : '/login'} className="btn-primary !px-8 !py-4">{user ? 'Xem đặc quyền của tôi' : 'Gia nhập AURA FASHION'}</Link>
        </div>
      </section>
    </div>
  );
}
