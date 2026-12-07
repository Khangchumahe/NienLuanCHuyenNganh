import { useState } from 'react';
import { ArrowLeft, Apple, Eye, EyeOff, Fingerprint, Scissors, Sparkles, Ticket } from 'lucide-react';
import { Link, Redirect } from '../lib/router';
import { useStore } from '../context/StoreContext';
import { DEMO_EMAIL } from '../data/user';

const PRIVILEGES = [
  [Ticket, 'Trunk show riêng tư', 'Ưu tiên tiếp cận các mẫu sàn diễn đánh số và đặt hàng trước.'],
  [Sparkles, 'Stylist AI của AURA FASHION', 'Phối dáng trang phục bằng thuật toán và tủ đồ được cá nhân hóa.'],
  [Scissors, 'May đo cùng quản gia', 'Hẹn thử đồ tận nơi trên toàn quốc và chỉnh sửa may đo.'],
];

/** Chỉ cho phép quay lại đường dẫn nội bộ (chống open-redirect) */
const safeNext = (n) => (n && n.startsWith('/') && !n.startsWith('//') ? n : '/account');

export default function LoginPage({ query }) {
  const { user, login, toast } = useStore();
  const next = safeNext(query?.next);

  const [mode, setMode] = useState('signin'); // 'signin' | 'register'
  const [name, setName] = useState('');
  const [email, setEmail] = useState(DEMO_EMAIL);
  const [password, setPassword] = useState('aura2025');
  const [show, setShow] = useState(false);
  const [remember, setRemember] = useState(true);
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);

  // Đã đăng nhập (kể cả vừa đăng nhập xong) → chuyển về trang trước đó
  if (user) return <Redirect to={next} />;

  const register = mode === 'register';

  const switchMode = (m) => {
    setMode(m);
    setErrors({});
    if (m === 'register') { setEmail(''); setPassword(''); }
    else { setEmail(DEMO_EMAIL); setPassword('aura2025'); }
  };

  const validate = () => {
    const e = {};
    if (register && name.trim().length < 2) e.name = 'Vui lòng cho chúng tôi biết tên của bạn.';
    if (!/^\S+@\S+\.\S+$/.test(email)) e.email = 'Vui lòng nhập địa chỉ email hợp lệ.';
    if (password.length < (register ? 8 : 6)) e.password = `Mật khẩu phải có ít nhất ${register ? 8 : 6} ký tự.`;
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const submit = (ev) => {
    ev.preventDefault();
    if (!validate()) return;
    setLoading(true);
    // Giả lập độ trễ mạng; khi có API thật: await api.login(...) rồi gọi login(user)
    setTimeout(() => {
      login({ email, name });
      toast(register ? 'Chào mừng đến AURA FASHION — đã cộng 500 điểm vào tài khoản' : 'Chào mừng bạn quay lại AURA FASHION');
    }, 600);
  };

  const quick = (label) => {
    toast(`Đăng nhập bằng ${label} (demo)`);
    login({ email: DEMO_EMAIL });
  };

  const forgot = () => {
    if (!/^\S+@\S+\.\S+$/.test(email)) return setErrors({ email: 'Hãy nhập email trước, rồi mới yêu cầu đặt lại mật khẩu.' });
    setErrors({});
    toast(`Đã gửi liên kết đặt lại mật khẩu tới ${email}`);
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-stone-50 p-8">
      <div className="grid w-full max-w-[1120px] grid-cols-[1fr_1.05fr] overflow-hidden rounded-2xl bg-white shadow-2xl">
        {/* manifeste */}
        <aside className="relative flex min-h-[760px] flex-col justify-between overflow-hidden bg-black p-12 text-stone-50">
          <svg className="pointer-events-none absolute inset-0 h-full w-full opacity-[0.07]" aria-hidden="true">
            <defs><pattern id="lg" width="56" height="56" patternUnits="userSpaceOnUse"><path d="M56 0H0V56" fill="none" stroke="#fff" strokeWidth="0.6" /></pattern></defs>
            <rect width="100%" height="100%" fill="url(#lg)" />
          </svg>
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-black/80 via-black/60 to-black/95" />

          <div className="relative">
            <Link to="/" className="mb-10 inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-stone-400 transition hover:text-stone-50"><ArrowLeft className="size-3.5" /> Về cửa hàng</Link>
            <div className="flex items-center">
              <span className="flex h-10 w-6 items-center justify-center rounded-full bg-white/10 font-display text-base font-semibold backdrop-blur-md">M</span>
              <div className="pl-3">
                <p className="font-display text-xl font-medium uppercase leading-6 tracking-widest">AURA<br />FASHION</p>
                <p className="mt-1 text-[10px] font-semibold uppercase tracking-widest text-orange-200">Haute Couture • Việt Nam</p>
              </div>
            </div>
          </div>

          <div className="relative">
            <p className="text-[10px] font-semibold uppercase tracking-[0.25em] text-orange-200">Tuyên ngôn</p>
            <blockquote className="mt-4 font-display text-3xl leading-[1.3] text-stone-50">“Phong cách là sự thể hiện sâu sắc, rất riêng tư của kiến trúc bên trong mỗi người.”</blockquote>
            <p className="mt-4 text-xs uppercase tracking-wider text-stone-300">— Julien Delacroix, Giám đốc sáng tạo</p>
          </div>

          <div className="relative">
            <p className="mb-4 text-[10px] font-semibold uppercase tracking-[0.25em] text-orange-200">Đặc quyền thành viên</p>
            <ul className="space-y-4">
              {PRIVILEGES.map(([Icon, t, d]) => (
                <li key={t} className="flex gap-4 rounded-lg bg-white/5 p-4">
                  <Icon className="mt-0.5 size-5 shrink-0 text-orange-200" strokeWidth={1.4} />
                  <div><p className="text-sm font-semibold">{t}</p><p className="mt-0.5 text-xs leading-5 text-stone-300">{d}</p></div>
                </li>
              ))}
            </ul>
          </div>
        </aside>

        {/* form */}
        <section className="flex flex-col justify-center p-14">
          <div className="mb-8 flex rounded-lg bg-stone-100 p-1" role="tablist">
            {[['signin', 'Đăng nhập'], ['register', 'Tạo tài khoản']].map(([id, label]) => (
              <button key={id} type="button" role="tab" aria-selected={mode === id} onClick={() => switchMode(id)} className={`flex-1 rounded-md py-2.5 text-center text-xs font-semibold uppercase tracking-wider transition ${mode === id ? 'bg-white text-stone-900 shadow-soft' : 'text-zinc-700 hover:text-stone-900'}`}>
                {label}
              </button>
            ))}
          </div>

          <h1 className="display text-4xl">{register ? 'Gia nhập AURA FASHION' : 'Chào mừng đến AURA FASHION'}</h1>
          <p className="mt-2 text-sm leading-6 text-zinc-700">{register ? 'Yêu cầu tài khoản AURA FASHION và nhận 500 điểm chào mừng.' : 'Xác thực danh tính khách hàng để xem các tuyển chọn riêng của bạn.'}</p>

          <div className="mt-7 grid grid-cols-3 gap-3">
            <button type="button" onClick={() => quick('Apple')} className="btn-outline !normal-case !tracking-normal !text-sm !font-medium"><Apple className="size-4" /> Apple</button>
            <button type="button" onClick={() => quick('Google')} className="btn-outline !normal-case !tracking-normal !text-sm !font-medium"><span className="font-semibold">G</span> Google</button>
            <button type="button" onClick={() => quick('Passkey')} className="btn-outline !normal-case !tracking-normal !text-sm !font-medium"><Fingerprint className="size-4" /> Passkey</button>
          </div>

          <div className="my-6 flex items-center gap-4"><span className="h-px flex-1 bg-stone-200" /><span className="text-[10px] font-semibold uppercase tracking-[0.2em] text-zinc-700">Hoặc dùng tài khoản</span><span className="h-px flex-1 bg-stone-200" /></div>

          <form onSubmit={submit} noValidate className="space-y-5">
            {register && (
              <Field label="Họ và tên" error={errors.name}>
                <input className="field" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" placeholder="Nguyễn Minh Anh" aria-invalid={!!errors.name} />
              </Field>
            )}
            <Field label="Địa chỉ email" error={errors.email}>
              <input className="field" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" placeholder="name@aurafashion.vn" aria-invalid={!!errors.email} />
            </Field>
            <Field label="Mật khẩu" error={errors.password}>
              <div className="relative">
                <input className="field pr-11" type={show ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete={register ? 'new-password' : 'current-password'} placeholder="••••••••" aria-invalid={!!errors.password} />
                <button type="button" onClick={() => setShow((s) => !s)} className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-2 text-zinc-700 hover:text-stone-900" aria-label={show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'}>
                  {show ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                </button>
              </div>
            </Field>

            {!register && (
              <div className="flex items-center justify-between">
                <label className="flex cursor-pointer items-center gap-2 text-xs text-zinc-700">
                  <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} className="size-4 accent-stone-900" /> Ghi nhớ thiết bị này
                </label>
                <button type="button" onClick={forgot} className="text-xs font-medium text-zinc-700 underline underline-offset-4 hover:text-stone-900">Quên mật khẩu?</button>
              </div>
            )}

            <button type="submit" disabled={loading} className="btn-primary w-full !py-4">
              {loading ? 'Đang xác thực…' : register ? 'Yêu cầu tài khoản AURA FASHION' : 'Vào AURA FASHION'}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-zinc-700">
            {register ? 'Đã có tài khoản?' : 'Chưa có tài khoản?'}{' '}
            <button type="button" onClick={() => switchMode(register ? 'signin' : 'register')} className="font-semibold text-stone-900 underline underline-offset-4">
              {register ? 'Đăng nhập' : 'Yêu cầu tài khoản AURA FASHION'}
            </button>
          </p>
          {!register && <p className="mt-4 text-center text-[11px] text-zinc-700/70">Thông tin demo đã được điền sẵn — chỉ cần bấm “Vào AURA FASHION”.</p>}
        </section>
      </div>
    </div>
  );
}

function Field({ label, error, children }) {
  return (
    <label className="block">
      <span className="eyebrow mb-2 block !text-[11px]">{label}</span>
      {children}
      {error && <span className="mt-1.5 block text-xs font-medium text-red-800" role="alert">{error}</span>}
    </label>
  );
}
