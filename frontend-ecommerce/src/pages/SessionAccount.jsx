import { Link, navigate } from '../lib/router';
import { useAuth } from '../context/AuthContext';
import { managementLinks, nativeUrl } from '../lib/nativePages';
import ProfileEditor from './ProfileEditor';

export default function SessionAccount({ profile = false }) {
  const { user, busy, error, refresh, logout } = useAuth();
  async function signOut() { try { await logout(); navigate('/'); } catch { /* error rendered below */ } }
  return <div className="shell py-10">
    <p className="eyebrow">Tài khoản · Phiên Flask</p>
    <h1 className="display mt-3 text-4xl">{profile ? 'Hồ sơ khách hàng' : 'Tài khoản AURA'}</h1>
    <section className="card mt-6 max-w-2xl p-8">
      <dl className="space-y-4 text-sm">
        {[['Họ tên',user.name],['Email',user.email],['Điện thoại',user.phone || 'Chưa cung cấp'],['ID',user.id],['Vai trò',user.role]].map(([label,value])=><div key={label}><dt className="font-semibold">{label}</dt><dd className="break-words">{value}</dd></div>)}
      </dl>
      <p className="mt-6 text-sm text-stone-600">Thông tin tài khoản từ API xác thực. Khách hàng có thể sửa họ tên và điện thoại ở trang hồ sơ. Các thông tin khác chỉ đọc.</p>
      {user.role !== 'CUSTOMER' && <p className="mt-3 text-sm">Tài khoản quản lý: chức năng quản trị vẫn sử dụng giao diện Flask riêng, không cấp quyền từ React.</p>}
      <div className="mt-4 flex flex-wrap gap-3">{managementLinks(user.role).map(item=><a key={item.path} href={nativeUrl(item.path)} className="btn-outline">{item.label} · Flask</a>)}</div>
      {error && <p role="alert" className="mt-4 text-red-800">{error}</p>}
      <div className="mt-6 flex flex-wrap gap-3">
        <button type="button" disabled={busy} onClick={refresh} className="btn-outline">Kiểm tra lại phiên</button>
        <button type="button" disabled={busy} onClick={signOut} className="btn-primary">{busy ? 'Đang xử lý…' : 'Đăng xuất'}</button>
        <Link to={profile ? '/account' : '/profile'} className="btn-outline">{profile ? 'Về tài khoản' : 'Xem hồ sơ'}</Link>
        {user.role==='CUSTOMER'&&<><Link to="/order" className="btn-outline">Đơn hàng của tôi</Link><Link to="/wishlist" className="btn-outline">Danh sách yêu thích</Link></>}
      </div>
    </section>
    {profile && user.role === 'CUSTOMER' && <ProfileEditor key={user.id}/>}
  </div>;
}
export function PendingCheckout({ title }) {
  return <div className="shell py-12"><h1 className="display text-4xl">{title}</h1><p className="mt-4 text-sm">Chức năng đang chờ tích hợp API ở giai đoạn UI.4–UI.6. Tạm khóa nghiệp vụ mô phỏng để không trộn tài khoản thật với đơn hàng giả.</p><Link to="/catalog" className="btn-primary mt-6 inline-flex">Xem sản phẩm</Link></div>;
}
