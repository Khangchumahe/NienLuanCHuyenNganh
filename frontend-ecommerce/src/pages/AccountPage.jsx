import { useState } from 'react';
import { Check, Crown, Gift, Lock, MapPin, Pencil, Ruler, ScrollText, UserRound } from 'lucide-react';
import { Link } from '../lib/router';
import { useStore } from '../context/StoreContext';
import { MEASURE_LABELS, REWARDS, TIERS, nextTier } from '../data/user';
import { Breadcrumb, Switch } from '../components/ui';
import { money } from '../lib/pricing';

const TABS = [
  { id: 'dossier', label: 'Hồ sơ khách hàng', icon: UserRound },
  { id: 'tiers', label: 'Hạng đặc quyền & quyền lợi', icon: Crown },
  { id: 'ledger', label: 'Sổ điểm & tích lũy', icon: ScrollText },
  { id: 'vault', label: 'Kho đổi quà', icon: Gift },
  { id: 'measurements', label: 'Số đo may đo', icon: Ruler },
  { id: 'sanctuaries', label: 'Địa chỉ & tùy chọn', icon: MapPin },
];

const fmt = (n) => n.toLocaleString('en-US');
const LEDGER_FILTERS = { all: 'Tất cả', earned: 'Đã nhận', redeemed: 'Đã đổi' };

export default function AccountPage() {
  const { user, tier } = useStore();
  const [tab, setTab] = useState('tiers');
  const next = nextTier(user.points);
  const progress = next ? Math.min(100, Math.round((user.points / next.min) * 100)) : 100;
  const display = `${user.honorific ? 'Bà ' : ''}${user.name}`;
  const initials = user.name.split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase();

  return (
    <div className="shell pt-7">
      <Breadcrumb items={[{ label: 'Bộ sưu tập', to: '/' }, { label: 'Đặc quyền & điểm thưởng' }]} />

      {/* heading */}
      <header className="mt-6 flex items-start justify-between gap-10">
        <div className="max-w-3xl">
          <p className="eyebrow flex items-center gap-2">Hồ sơ khách hàng <span>•</span> N° {user.clientNo} <span>•</span> Thành viên từ {user.memberSince}</p>
          <h1 className="display mt-3 text-6xl leading-[1.2]">{display}</h1>
          <p className="mt-4 text-sm leading-6 text-zinc-700">Chào mừng đến không gian riêng của bạn. Quyền lợi phân bổ cá nhân, đặc quyền chỉnh sửa may đo và phần thưởng theo hạng được đồng bộ trên mọi salon toàn quốc.</p>
        </div>
        <div className="card flex shrink-0 items-center gap-4 p-4 pr-6">
          <span className="flex size-12 items-center justify-center rounded-lg bg-stone-900 font-display text-lg text-stone-50">MA</span>
          <div>
            <p className="eyebrow !text-[10px]">Quản gia salon cấp cao</p>
            <p className="text-sm font-semibold">Gia Bảo T.</p>
            <p className="text-xs text-zinc-700">Cửa hàng TP.HCM • 142 Đồng Khởi, Quận 1</p>
          </div>
        </div>
      </header>

      {/* stat cards */}
      <section className="mt-9 grid grid-cols-4 gap-5" aria-label="Trạng thái">
        <div className="card bg-stone-900 p-6 !text-stone-50">
          <p className="text-xs font-semibold uppercase tracking-wide text-stone-400">Hạng hiện tại</p>
          <p className="mt-4 flex items-center gap-2 text-xs font-semibold uppercase tracking-widest"><Crown className="size-4 text-orange-200" /> {tier.no}</p>
          <p className="display mt-1 text-3xl !text-stone-50">{tier.name}</p>
          <p className="mt-2 text-xs text-stone-400">Đầy đủ đặc quyền tại mọi salon</p>
        </div>
        <div className="card p-6">
          <p className="eyebrow">Mức ưu đãi AURA FASHION</p>
          <p className="display mt-4 text-5xl">{Math.round(tier.rate * 100)}%</p>
          <p className="mt-1 text-xs font-semibold uppercase tracking-wide">Riêng bạn</p>
          <p className="mt-2 text-xs text-zinc-700">Tự động áp dụng khi thanh toán tại salon.</p>
        </div>
        <div className="card p-6">
          <p className="eyebrow">Điểm tích lũy</p>
          <p className="mt-4 flex items-baseline gap-2"><span className="display text-5xl">{fmt(user.points)}</span><span className="eyebrow">điểm</span></p>
          <div className="mt-2 flex items-center justify-between">
            <p className="text-xs text-zinc-700">Giá trị quy đổi: <b className="text-stone-900">{money(user.points * 250)}</b></p>
            <button type="button" onClick={() => setTab('vault')} className="rounded-md bg-stone-900 px-3 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-stone-50 hover:bg-black">Đổi quà</button>
          </div>
        </div>
        <div className="card p-6">
          <p className="eyebrow">{next ? `Mục tiêu ${next.name}` : 'Đã đạt hạng cao nhất'}</p>
          <p className="display mt-4 text-5xl">{progress}%</p>
          <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-stone-200" role="progressbar" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}>
            <div className="h-full rounded-full bg-stone-900 transition-all duration-700" style={{ width: `${progress}%` }} />
          </div>
          <p className="mt-2 text-xs text-zinc-700">{next ? <><b className="text-stone-900">{fmt(next.min - user.points)}</b> điểm nữa để lên {next.no.replace('HẠNG', 'Hạng')} • hạng kế tiếp: {next.name} ({fmt(next.min / 1000)}K điểm)</> : 'Bạn đang ở đẳng cấp bảo trợ cao nhất.'}</p>
        </div>
      </section>

      {/* tabs */}
      <div className="mt-10 grid grid-cols-[17rem_minmax(0,1fr)] items-start gap-8">
        <nav className="card sticky top-32 p-2" aria-label="Các mục tài khoản" role="tablist" aria-orientation="vertical">
          {TABS.map((t) => (
            <button key={t.id} type="button" role="tab" aria-selected={tab === t.id} onClick={() => setTab(t.id)} className={`flex w-full items-center gap-3 rounded-lg px-4 py-3 text-left text-xs font-semibold uppercase leading-4 tracking-wide transition ${tab === t.id ? 'bg-stone-900 text-stone-50' : 'text-zinc-700 hover:bg-stone-100 hover:text-stone-900'}`}>
              <t.icon className="size-4 shrink-0" strokeWidth={1.6} /> {t.label}
            </button>
          ))}
        </nav>

        <div key={tab} className="min-w-0 animate-fade-up" role="tabpanel">
          {tab === 'dossier' && <Dossier />}
          {tab === 'tiers' && <Tiers onVault={() => setTab('vault')} />}
          {tab === 'ledger' && <Ledger />}
          {tab === 'vault' && <Vault />}
          {tab === 'measurements' && <Measurements />}
          {tab === 'sanctuaries' && <Sanctuaries />}
        </div>
      </div>
    </div>
  );
}

function Panel({ eyebrow, title, intro, action, children }) {
  return (
    <section>
      <div className="mb-6 flex items-end justify-between gap-6">
        <div className="max-w-2xl">
          <p className="eyebrow mb-2">{eyebrow}</p>
          <h2 className="display text-4xl">{title}</h2>
          {intro && <p className="mt-3 text-sm leading-6 text-zinc-700">{intro}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

/* ---------- 1. Dossier ---------- */
function Dossier() {
  const { user } = useStore();
  const rows = [
    ['Họ tên', `${user.honorific} ${user.name}`.trim()],
    ['Email', user.email],
    ['Số điện thoại riêng', user.phone || '—'],
    ['Mã khách hàng', user.clientNo],
    ['Ngôn ngữ', user.language],
    ['Hình thức liên hệ', user.communication],
  ];
  return (
    <Panel eyebrow="Hồ sơ khách hàng" title="Hồ sơ riêng của bạn" action={<Link to="/profile" className="btn-primary"><Pencil className="size-3.5" /> Chỉnh sửa hồ sơ</Link>}>
      <dl className="card grid grid-cols-2 gap-x-10 gap-y-6 p-8">
        {rows.map(([k, v]) => (
          <div key={k}><dt className="eyebrow">{k}</dt><dd className="mt-1.5 text-sm">{v}</dd></div>
        ))}
      </dl>
      <div className="mt-5 grid grid-cols-3 gap-5">
        {[['Trang phục đang được chăm sóc tại cửa hàng', '4 tác phẩm'], ['Sản phẩm đã mua', '28 món'], ['Ưu tiên salon toàn quốc', 'Đặt chỗ tức thì']].map(([k, v]) => (
          <div key={k} className="card p-6"><p className="eyebrow">{k}</p><p className="display mt-3 text-2xl">{v}</p></div>
        ))}
      </div>
    </Panel>
  );
}

/* ---------- 2. Tiers ---------- */
function Tiers({ onVault }) {
  const { tier, user } = useStore();
  return (
    <Panel eyebrow="Kiến trúc của sự độc quyền" title="Hạng đặc quyền & quyền lợi" intro="Hạng đặc quyền tại AURA FASHION được gia hạn hằng năm, mang lại các buổi tư vấn salon riêng, quyền đặt trước mẫu sàn diễn may đo và hạn mức mua sắm theo hạng." action={<span className="chip">Chu kỳ 2025</span>}>
      <div className="grid grid-cols-2 gap-5 xl:grid-cols-4">
        {TIERS.map((t) => {
          const state = t.id < tier.id ? 'done' : t.id === tier.id ? 'current' : 'locked';
          return (
            <article key={t.id} className={`relative flex flex-col rounded-xl p-6 shadow-soft transition ${state === 'current' ? 'bg-stone-900 text-stone-50 ring-1 ring-stone-900' : 'bg-white'} ${state === 'locked' ? 'opacity-80' : ''}`}>
              <div className="flex items-center justify-between">
                <p className={`text-xs font-semibold uppercase tracking-widest ${state === 'current' ? 'text-orange-200' : 'text-zinc-700'}`}>{t.no}</p>
                {state === 'done' && <span className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider text-stone-600"><Check className="size-3" /> Hoàn thành</span>}
                {state === 'locked' && <Lock className="size-3.5 text-zinc-700" />}
              </div>
              <p className={`mt-1 text-[11px] ${state === 'current' ? 'text-stone-400' : 'text-zinc-700'}`}>{t.range}</p>
              <h3 className={`display mt-4 text-2xl ${state === 'current' ? '!text-stone-50' : ''}`}>{t.name}</h3>
              <p className={`mt-1 text-xs ${state === 'current' ? 'text-stone-300' : 'text-zinc-700'}`}>{t.tagline}</p>
              <p className="display mt-5 text-4xl ">{Math.round(t.rate * 100)}%<span className={`ml-2 align-middle text-[10px] font-semibold uppercase tracking-wider ${state === 'current' ? 'text-stone-400' : 'text-zinc-700'}`}>Giảm giá đặc quyền khi thanh toán</span></p>
              <ul className="mt-5 flex-1 space-y-2.5 border-t border-current/10 pt-5">
                {t.perks.map((p) => (
                  <li key={p} className="flex gap-2 text-xs leading-5"><Check className={`mt-0.5 size-3.5 shrink-0 ${state === 'current' ? 'text-orange-200' : 'text-stone-600'}`} />{p}</li>
                ))}
              </ul>
              <p className={`mt-5 text-[10px] font-semibold uppercase tracking-widest ${state === 'current' ? 'text-orange-200' : 'text-zinc-700'}`}>
                {state === 'current' ? 'Hạng hiện tại • Đang hoạt động' : state === 'locked' ? `Còn ${fmt(Math.max(0, t.min - user.points))} điểm` : 'Đã đạt'}
              </p>
            </article>
          );
        })}
      </div>

      <div className="mt-6 flex items-center justify-between gap-10 rounded-xl bg-stone-200 p-8">
        <div className="max-w-2xl">
          <p className="eyebrow mb-2">Đặc quyền tự động</p>
          <h3 className="display text-2xl">Tích hợp thanh toán liền mạch</h3>
          <p className="mt-2 text-sm leading-6 text-zinc-700">Ưu đãi {Math.round(tier.rate * 100)}% hạng {tier.name} của bạn được tự động ghi nhận khi kiểm tra giỏ hàng trên aurafashion.vn và trong các buổi hẹn trực tiếp tại cửa hàng ở TP. Hồ Chí Minh, Hà Nội, Đà Nẵng và Hải Phòng.</p>
        </div>
        <button type="button" onClick={onVault} className="btn-primary shrink-0">Xem kho quà</button>
      </div>
    </Panel>
  );
}

/* ---------- 3. Ledger ---------- */
function Ledger() {
  const { user } = useStore();
  const [filter, setFilter] = useState('all');
  // Số dư chạy: lùi từ số điểm hiện tại
  let bal = user.points;
  const rows = user.ledger.map((l) => { const r = { ...l, balance: bal }; bal -= l.pts; return r; });
  const shown = rows.filter((r) => filter === 'all' || (filter === 'earned' ? r.pts > 0 : r.pts < 0));
  return (
    <Panel eyebrow="Sổ điểm & tích lũy" title="Mỗi điểm đều được ghi lại" action={
      <div className="flex gap-1 rounded-lg bg-stone-100 p-1">
        {['all', 'earned', 'redeemed'].map((f) => (
          <button key={f} type="button" onClick={() => setFilter(f)} aria-pressed={filter === f} className={`rounded-md px-3 py-1.5 text-xs font-semibold uppercase tracking-wider transition ${filter === f ? 'bg-stone-900 text-stone-50' : 'text-zinc-700 hover:bg-stone-200'}`}>{LEDGER_FILTERS[f]}</button>
        ))}
      </div>
    }>
      <div className="card overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead><tr className="eyebrow border-b border-stone-200 bg-stone-50"><th className="px-6 py-3">Ngày</th><th>Mô tả</th><th className="text-right">Điểm</th><th className="px-6 text-right">Số dư</th></tr></thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.id} className="border-b border-stone-100 last:border-0">
                <td className="whitespace-nowrap px-6 py-4 text-zinc-700">{r.date}</td>
                <td className="py-4 pr-4">{r.label}</td>
                <td className={`py-4 text-right font-semibold ${r.pts > 0 ? 'text-emerald-800' : 'text-red-800'}`}>{r.pts > 0 ? '+' : '−'}{fmt(Math.abs(r.pts))}</td>
                <td className="px-6 py-4 text-right text-zinc-700">{fmt(r.balance)}</td>
              </tr>
            ))}
            {!shown.length && <tr><td colSpan={4} className="px-6 py-12 text-center text-zinc-700">Không có giao dịch nào cho bộ lọc này.</td></tr>}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}

/* ---------- 4. Vault ---------- */
function Vault() {
  const { user, redeem } = useStore();
  return (
    <Panel eyebrow="Kho đổi quà" title="Đổi điểm lấy quà" intro={`Bạn hiện có ${fmt(user.points)} điểm (tương đương ${money(user.points * 250)} tín dụng).`}>
      <div className="grid grid-cols-2 gap-5 xl:grid-cols-3">
        {REWARDS.map((r) => {
          const owned = user.redeemed.includes(r.id);
          const short = r.cost - user.points;
          return (
            <article key={r.id} className="card flex flex-col p-6">
              <Gift className="size-6 text-stone-600" strokeWidth={1.3} />
              <h3 className="mt-4 text-base font-semibold">{r.name}</h3>
              <p className="mt-1 flex-1 text-xs leading-5 text-zinc-700">{r.desc}</p>
              <p className="display mt-5 text-3xl">{fmt(r.cost)} <span className="eyebrow">điểm</span></p>
              <button type="button" disabled={owned || short > 0} onClick={() => redeem(r)} className={`mt-4 ${owned ? 'btn-outline' : 'btn-primary'}`}>
                {owned ? <><Check className="size-3.5" /> Đã có trong kho quà</> : short > 0 ? `Còn ${fmt(short)} điểm` : 'Đổi quà'}
              </button>
            </article>
          );
        })}
      </div>
    </Panel>
  );
}

/* ---------- 5. Measurements ---------- */
function Measurements() {
  const { user } = useStore();
  const m = user.measurements;
  const keys = ['height', 'bust', 'waist', 'hips', 'shoulder', 'sleeve', 'inseam'];
  return (
    <Panel eyebrow="Số đo may đo" title="Số đo của bạn" intro="Elena và thợ may dùng số đo này để hiệu chỉnh mọi gợi ý và chỉnh sửa." action={<Link to="/profile" className="btn-primary"><Pencil className="size-3.5" /> Cập nhật trong hồ sơ</Link>}>
      <div className="grid grid-cols-4 gap-5">
        {keys.map((k) => (
          <div key={k} className="card p-6"><p className="eyebrow">{MEASURE_LABELS[k]}</p><p className="display mt-3 text-4xl">{m[k] || '—'}{m[k] ? <span className="ml-1 text-sm text-zinc-700">{m.unit}</span> : null}</p></div>
        ))}
        <div className="card bg-stone-900 p-6 !text-stone-50"><p className="text-xs font-semibold uppercase tracking-wide text-stone-400">Phom dáng ưa thích</p><p className="display mt-3 text-2xl !text-stone-50">{m.fit}</p></div>
      </div>
    </Panel>
  );
}

/* ---------- 6. Sanctuaries ---------- */
function Sanctuaries() {
  const { user, updateUser, toast } = useStore();
  const prefs = [
    ['newsletter', 'Bản tin salon riêng', 'Thư mời haute couture và các bản tuyển chọn sàn diễn theo mùa.'],
    ['runwayInvites', 'Thư mời sàn diễn & buổi trình diễn', 'Thư mời ưu tiên từ TP. Hồ Chí Minh, Hà Nội, Đà Nẵng và Hải Phòng.'],
    ['sms', 'Cập nhật giao hàng qua SMS', 'Thông báo trực tiếp khi bưu kiện đang vận chuyển.'],
    ['aiMemory', 'Để Elena ghi nhớ phong cách của tôi', 'Cá nhân hóa gợi ý dựa trên kho tủ đồ của bạn.'],
  ];
  return (
    <Panel eyebrow="Địa chỉ & tùy chọn" title="Nơi và cách chúng tôi liên hệ bạn" action={<Link to="/profile" className="btn-outline">Quản lý địa chỉ</Link>}>
      <div className="grid grid-cols-2 gap-5">
        <div className="card p-6">
          <p className="eyebrow mb-4">Địa chỉ đã đăng ký</p>
          {user.addresses.length ? user.addresses.map((a) => (
            <div key={a.id} className="mb-4 flex gap-3 last:mb-0"><MapPin className="mt-0.5 size-4 shrink-0 text-stone-600" strokeWidth={1.5} /><div><p className="text-sm font-semibold">{a.label} {a.isDefault && <span className="ml-1 rounded-full bg-stone-100 px-2 py-0.5 text-[10px] uppercase text-zinc-700">Mặc định</span>}</p><p className="text-xs text-zinc-700">{a.line}, {a.city}</p></div></div>
          )) : <p className="text-sm text-zinc-700">Chưa có địa chỉ nào. Hãy thêm trong hồ sơ của bạn.</p>}
        </div>
        <div className="card divide-y divide-stone-100 p-2">
          {prefs.map(([k, t, d]) => (
            <div key={k} className="flex items-center justify-between gap-6 p-4">
              <div><p className="text-sm font-medium">{t}</p><p className="mt-0.5 text-xs text-zinc-700">{d}</p></div>
              <Switch label={t} checked={!!user.prefs[k]} onChange={(v) => { updateUser({ prefs: { ...user.prefs, [k]: v } }); toast('Đã lưu tùy chọn'); }} />
            </div>
          ))}
        </div>
      </div>
    </Panel>
  );
}
