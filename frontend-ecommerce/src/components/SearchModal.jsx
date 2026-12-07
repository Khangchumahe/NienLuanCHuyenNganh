import { useEffect, useMemo, useRef, useState } from 'react';
import { CornerDownLeft, FileText, Search, Shirt } from 'lucide-react';
import { navigate } from '../lib/router';
import { useCatalog } from '../lib/useCatalog';
import { catalogPath } from '../lib/catalogApi';
import { money } from '../lib/pricing';
import { norm } from '../lib/text';

const PAGES = [
  { label: 'Bộ sưu tập — Trang chủ', to: '/' },
  { label: 'Sản phẩm — Capsule Thu Đông', to: '/catalog' },
  { label: 'Sàn diễn — Kho lưu trữ Việt Nam', to: '/runway' },
  { label: 'Stylist AI — Elena', to: '/stylist' },
  { label: 'Giỏ hàng', to: '/cart' },
  { label: 'Sản phẩm yêu thích', to: '/wishlist' },
  { label: 'Đặc quyền & Điểm thưởng', to: '/account' },
  { label: 'Hồ sơ khách hàng', to: '/profile' },
  { label: 'Theo dõi đơn hàng', to: '/order' },
];

/** Command palette: ⌘K / Ctrl+K mở, ↑↓ chọn, Enter đi, Esc đóng */
export default function SearchModal({ open, onClose }) {
  const [q, setQ] = useState('');
  const [idx, setIdx] = useState(0);
  const input = useRef(null);

  const resource = useCatalog(open ? catalogPath({search:q}) : null);
  const results = useMemo(() => {
    const s = norm(q.trim());
    const prods = (resource.data || []).slice(0, s ? 6 : 4).map((p) => ({ type: 'product', p, to: `/product/${p.id}` }));
    const pages = PAGES.filter((pg) => !s || norm(pg.label).includes(s)).slice(0, s ? 4 : 5).map((pg) => ({ type: 'page', pg, to: pg.to }));
    return [...prods, ...pages];
  }, [q, resource.data]);

  useEffect(() => {
    if (open) {
      setQ('');
      setIdx(0);
      setTimeout(() => input.current?.focus(), 30);
    }
  }, [open]);
  useEffect(() => setIdx(0), [q]);

  const go = (r) => {
    if (!r) return;
    onClose();
    navigate(r.to);
  };

  const onKey = (e) => {
    if (e.key === 'Escape') onClose();
    else if (e.key === 'ArrowDown') { e.preventDefault(); setIdx((i) => Math.max(0, Math.min(results.length - 1, i + 1))); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setIdx((i) => Math.max(0, i - 1)); }
    else if (e.key === 'Enter') go(results[idx]);
  };

  if (!open) return null;
  return (
    <div className="no-print fixed inset-0 z-[60] flex items-start justify-center bg-stone-900/40 px-6 pt-[14vh] backdrop-blur-sm animate-fade-in" onMouseDown={onClose} role="dialog" aria-modal="true" aria-label="Tìm kiếm">
      <div className="w-full max-w-2xl overflow-hidden rounded-2xl bg-white shadow-float" onMouseDown={(e) => e.stopPropagation()}>
        <div className="flex items-center gap-3 border-b border-stone-100 px-5">
          <Search className="size-4 text-zinc-700" />
          <input ref={input} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={onKey} placeholder="Tìm sản phẩm, chất liệu, trang…" className="h-14 flex-1 bg-transparent text-sm outline-none placeholder:text-zinc-700/60" />
          <kbd className="rounded-sm bg-stone-100 px-1.5 py-0.5 text-[10px] text-zinc-700">ESC</kbd>
        </div>
        <ul className="max-h-[50vh] overflow-y-auto p-2">
          {resource.loading && <li className="p-3 text-xs">Đang tìm trên backend…</li>}
          {resource.error && <li className="p-3 text-xs text-red-800">{resource.error}</li>}
          {!resource.loading && !resource.error && results.length === 0 && <li className="px-4 py-10 text-center text-sm text-zinc-700">Không có kết quả cho “{q}”.</li>}
          {results.map((r, i) => (
            <li key={r.to + i}>
              <button
                type="button"
                onMouseEnter={() => setIdx(i)}
                onClick={() => go(r)}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left transition ${i === idx ? 'bg-stone-100' : ''}`}
              >
                {r.type === 'product' ? <Shirt className="size-4 shrink-0 text-zinc-700" strokeWidth={1.5} /> : <FileText className="size-4 shrink-0 text-zinc-700" strokeWidth={1.5} />}
                <span className="flex-1 truncate text-sm">{r.type === 'product' ? r.p.name : r.pg.label}</span>
                <span className="text-xs text-zinc-700">{r.type === 'product' ? r.p.price === null ? 'Chưa có giá' : money(r.p.price) : 'Trang'}</span>
                {i === idx && <CornerDownLeft className="size-3.5 text-zinc-700" />}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
