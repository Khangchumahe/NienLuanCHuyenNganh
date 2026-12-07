import { useState } from 'react';
import { ArrowLeft, Eye, EyeOff, Scissors, Sparkles, Ticket } from 'lucide-react';
import { Link, Redirect } from '../lib/router';
import { useAuth } from '../context/AuthContext';
import { safeNext } from '../lib/authApi';

const PRIVILEGES = [
  [Ticket, 'Trunk show riêng tư', 'Ưu tiên tiếp cận các mẫu sàn diễn đánh số và đặt hàng trước.'],
  [Sparkles, 'Stylist AI của AURA FASHION', 'Phối dáng trang phục bằng thuật toán và tủ đồ được cá nhân hóa.'],
  [Scissors, 'May đo cùng quản gia', 'Hẹn thử đồ tận nơi trên toàn quốc và chỉnh sửa may đo.'],
];

export default function LoginPage({ query }) {
  const { user, status, busy, error, login, register: createAccount, refresh } = useAuth();
  const next = safeNext(query?.next);

  const [mode, setMode] = useState('signin'); // 'signin' | 'register'
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [show, setShow] = useState(false);
  const [phone, setPhone] = useState('');
  const [notice, setNotice] = useState('');
  const [failure, setFailure] = useState('');
  const [errors, setErrors] = useState({});
  const loading = busy;

  // Đã đăng nhập (kể cả vừa đăng nhập xong) → chuyển về trang trước đó
  if (status === 'loading') return <p className="shell py-12" role="status">Đang kiểm tra phiên đăng nhập…</p>;
  if (status === 'error') return <div className="shell py-12"><p role="alert">{error}</p><button onClick={refresh} className="btn-outline mt-4">Thử lại</button></div>;
  if (user) return <Redirect to={next} />;

  const register = mode === 'register';

  const switchMode = (m) => {
    setMode(m);
    setErrors({});
    setPassword(''); setNotice(''); setFailure('');
  };

  const validate = () => {
    const e = {};
    if (register && name.trim().length < 2) e.name = 'Vui lòng cho chúng tôi biết tên của bạn.';
    if (!/^\S+@\S+\.\S+$/.test(email)) e.email = 'Vui lòng nhập địa chỉ email hợp lệ.';
    if (!password || (register && password.length < 8) || password.length > 1024) e.password = register ? 'Mật khẩu từ 8 đến 1024 ký tự.' : 'Vui lòng nhập mật khẩu hợp lệ.';
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const submit = async (ev) => {
    ev.preventDefault();
    if (loading || !validate()) return;
    setFailure(''); setNotice('');
    try {
      if (register) {
        await createAccount({email, password, name, phone});
        setMode('signin'); setPassword(''); setNotice('Đã tạo tài khoản. Vui lòng đăng nhập bằng mật khẩu vừa đăng ký.');
      } else {
        await login({email, password});
        setPassword('');
      }
    } catch (err) { setFailure(err.message); }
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
            <p className="mb-4 text-[10px] font-semibold uppercase tracking-[0.25em] text-orange-200">Tính năng giao diện (prototype)</p>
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
              <button key={id} type="button" role="tab" aria-selected={mode === id} disabled={loading} onClick={() => switchMode(id)} className={`flex-1 rounded-md py-2.5 text-center text-xs font-semibold uppercase tracking-wider transition ${mode === id ? 'bg-white text-stone-900 shadow-soft' : 'text-zinc-700 hover:text-stone-900'}`}>
                {label}
              </button>
            ))}
          </div>

          <h1 className="display text-4xl">{register ? 'Gia nhập AURA FASHION' : 'Chào mừng đến AURA FASHION'}</h1>
          <p className="mt-2 text-sm leading-6 text-zinc-700">{register ? 'Tạo tài khoản khách hàng thử nghiệm trong SQLite.' : 'Đăng nhập bằng tài khoản đã đăng ký với Flask.'}</p>

          <p className="mt-5 text-xs text-stone-600">Chỉ hỗ trợ email và mật khẩu. Chưa hỗ trợ OAuth, Passkey, ghi nhớ dài hạn hoặc đặt lại mật khẩu.</p>
          {notice && <p role="status" className="mt-3 text-sm text-green-800">{notice}</p>}
          {failure && <p role="alert" className="mt-3 text-sm text-red-800">{failure}</p>}
          <form onSubmit={submit} noValidate className="mt-6 space-y-5">
            {register && (
              <Field label="Họ và tên" error={errors.name}>
                <input className="field" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" placeholder="Nguyễn Minh Anh" aria-invalid={!!errors.name} />
              </Field>
            )}
            <Field label="Địa chỉ email" error={errors.email}>
              <input maxLength={254} className="field" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" placeholder="name@aurafashion.vn" aria-invalid={!!errors.email} />
            </Field>
            <Field label="Mật khẩu" error={errors.password}>
              <div className="relative">
                <input maxLength={1024} className="field pr-11" type={show ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete={register ? 'new-password' : 'current-password'} placeholder="••••••••" aria-invalid={!!errors.password} />
                <button type="button" onClick={() => setShow((s) => !s)} className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-2 text-zinc-700 hover:text-stone-900" aria-label={show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'}>
                  {show ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                </button>
              </div>
            </Field>

            {register && <Field label="Điện thoại (không bắt buộc)"><input className="field" type="tel" autoComplete="tel" maxLength={32} value={phone} onChange={e=>setPhone(e.target.value)} /></Field>}
            <button type="submit" disabled={loading} className="btn-primary w-full !py-4">
              {loading ? 'Đang xác thực…' : register ? 'Yêu cầu tài khoản AURA FASHION' : 'Vào AURA FASHION'}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-zinc-700">
            {register ? 'Đã có tài khoản?' : 'Chưa có tài khoản?'}{' '}
            <button type="button" disabled={loading} onClick={() => switchMode(register ? 'signin' : 'register')} className="font-semibold text-stone-900 underline underline-offset-4">
              {register ? 'Đăng nhập' : 'Yêu cầu tài khoản AURA FASHION'}
            </button>
          </p>
          <p className="mt-4 text-center text-xs text-stone-600">Sử dụng dữ liệu thử nghiệm. Mật khẩu không được lưu trong localStorage.</p>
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
