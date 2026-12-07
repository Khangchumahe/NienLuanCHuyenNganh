import { useState } from 'react';
import { ArrowRight } from 'lucide-react';
import { Link } from '../lib/router';
import { useStore } from '../context/StoreContext';

const COLUMNS = [
  { title: 'Quản gia boutique', items: [['Cửa hàng flagship', 'flagships'], ['Đặt lịch salon riêng', 'appointments'], ['Tư vấn phong cách từ xa', 'styling'], ['May đo theo yêu cầu', 'bespoke']] },
  { title: 'Dịch vụ khách hàng', items: [['Theo dõi đơn hàng', 'tracking'], ['Đổi trả tận tay', 'returns'], ['Bảo quản trang phục', 'preservation'], ['Đường dây quản gia', 'hotline']] },
  { title: 'Bền vững & Đạo đức', items: [['Tuyên ngôn tuần hoàn', 'circularity'], ['Nguồn gốc sợi & truy xuất', 'traceability'], ['Gìn giữ nghề thủ công', 'artisanal'], ['Cột mốc phát thải ròng bằng 0', 'netzero']] },
];

export default function Footer({ onInfo }) {
  const { toast } = useStore();
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');

  const subscribe = (e) => {
    e.preventDefault();
    if (!/^\S+@\S+\.\S+$/.test(email)) return setError('Vui lòng nhập địa chỉ email hợp lệ.');
    setError('');
    setEmail('');
    toast('Đăng ký bản tin chỉ là mô phỏng, chưa gửi dữ liệu.');
  };

  return (
    <footer className="no-print mt-24 border-t border-stone-200 bg-stone-100/60">
      <div className="shell py-16">
        <div className="grid grid-cols-[1.3fr_1fr_1fr_1fr] gap-12">
          <form onSubmit={subscribe} noValidate>
            <p className="eyebrow-ink">Bản tin Private Salon (prototype)</p>
            <p className="mt-3 max-w-xs text-xs leading-5 tracking-tight text-zinc-700">Chức năng minh họa, chưa tích hợp dịch vụ gửi thư.</p>
            <div className="relative mt-5 max-w-xs">
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Địa chỉ email của bạn" aria-label="Email" aria-invalid={!!error} className="field !rounded-lg !bg-white pr-12" />
              <button type="submit" className="absolute right-1.5 top-1.5 flex size-8 items-center justify-center rounded-md bg-stone-900 text-stone-50 transition hover:bg-black" aria-label="Đăng ký">
                <ArrowRight className="size-4" />
              </button>
            </div>
            {error && <p className="mt-2 text-xs text-red-800" role="alert">{error}</p>}
          </form>

          {COLUMNS.map((c) => (
            <div key={c.title}>
              <p className="eyebrow-ink">{c.title}</p>
              <ul className="mt-4 space-y-2.5">
                {c.items.map(([label, key]) => (
                  <li key={key}>
                    <button type="button" onClick={() => onInfo(key)} className="text-left text-xs tracking-tight text-zinc-700 transition hover:text-stone-900 hover:underline">{label}</button>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="mt-14 flex items-center justify-between border-t border-stone-200 pt-7">
          <p className="eyebrow">© 2025 AURA FASHION. Bảo lưu mọi quyền.</p>
          <div className="flex items-center gap-7">
            <button type="button" onClick={() => onInfo('legal')} className="eyebrow hover:text-stone-900">Pháp lý &amp; Quyền riêng tư</button>
            <button type="button" onClick={() => onInfo('terms')} className="eyebrow hover:text-stone-900">Điều khoản AURA FASHION</button>
            <button type="button" onClick={() => onInfo('accessibility')} className="eyebrow hover:text-stone-900">Tiêu chuẩn tiếp cận</button>
            <Link to="/stylist" className="eyebrow hover:text-stone-900">Stylist AI</Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
