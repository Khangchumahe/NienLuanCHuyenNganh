import {Heart} from 'lucide-react';
import {useAuth} from '../context/AuthContext';
import {useFavorites} from '../context/FavoriteContext';
import {Link} from '../lib/router';

export default function FavoriteButton({product,compact=false}){
  const {user,status}=useAuth();
  const {products,loading,error,busy,change,refresh}=useFavorites();
  if(status==='loading')return null;
  if(!user)return compact?null:<Link to={'/login?next='+encodeURIComponent('/product/'+product.id)} className="btn-outline">Đăng nhập để yêu thích</Link>;
  if(user.role!=='CUSTOMER')return null;
  if(!products){
    if(compact)return null;
    return <div className="text-sm">{loading?'Đang tải yêu thích…':<><p role="alert" className="text-red-800">{error||'Chưa xác nhận được yêu thích.'}</p><button type="button" onClick={refresh} className="btn-outline mt-2" disabled={busy}>Tải lại yêu thích</button></>}</div>;
  }
  const saved=products.some(p=>p.id===product.id);
  const label=saved?'Bỏ yêu thích':'Thêm vào yêu thích';
  return <div>
    <button type="button" aria-pressed={saved} aria-label={compact?label+' '+product.name:label} disabled={busy||loading} onClick={()=>change(product.id,!saved)} className="btn-outline inline-flex items-center gap-2"><Heart className="size-4" fill={saved?'currentColor':'none'}/>{compact?'Yêu thích':label}</button>
    {!compact&&error&&<p role="alert" className="mt-2 text-xs text-red-800">{error}</p>}
  </div>;
}
