import {useEffect,useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {readOrder} from '../lib/checkoutApi';
import {isProductId,formatVnd} from '../lib/catalogApi';
import {Link} from '../lib/router';
import {NativeLink} from './NativeFeature';
export default function CheckoutOrder({params}){
  const {user}=useAuth();
  const id=isProductId(params.id)?Number(params.id):null;
  const [revision,setRevision]=useState(0);
  const [state,setState]=useState(null);
  useEffect(()=>{
    if(!id||user?.role!=='CUSTOMER')return;
    const controller=new AbortController();let active=true;
    const timer=setTimeout(()=>controller.abort(),15000);
    readOrder(id,{signal:controller.signal}).then(data=>{if(active)setState({id,uid:user.id,revision,data});}).catch(err=>{if(active)setState({id,uid:user.id,revision,error:err.message});}).finally(()=>clearTimeout(timer));
    return()=>{active=false;clearTimeout(timer);controller.abort();};
  },[id,user?.id,user?.role,revision]);
  const current=state?.id===id&&state?.uid===user?.id&&state?.revision===revision?state:null;
  return <div className="shell py-10"><h1 className="display text-4xl">Đối chiếu đơn hàng</h1>
    {user?.role!=='CUSTOMER'?<p className="mt-4">Chỉ dành cho CUSTOMER.</p>:!id?<p role="alert" className="mt-4">ID đơn hàng không hợp lệ.</p>:!current?<p role="status" className="mt-4">Đang đọc đơn từ Flask…</p>:current.error?<p role="alert" className="mt-4 text-red-800">{current.error}</p>:<section className="card mt-6 p-6">
      <p className="font-semibold">{current.data.order.order_code}</p><p className="mt-2">Trạng thái: {current.data.order.status}</p><p className="mt-2">Tổng tiền: {formatVnd(current.data.order.total_amount)}</p>
      <h2 className="mt-5 font-semibold">Sản phẩm đã đặt</h2>
      {current.data.items.map(item=><div key={item.variant_id} className="mt-3 border-b pb-2 text-sm">{item.name} · {item.sku} · {item.color}/{item.size} · SL {item.quantity} · {formatVnd(item.subtotal)}</div>)}
      <h2 className="mt-5 font-semibold">Lịch sử trạng thái</h2>
      {current.data.history.length?current.data.history.map((h,i)=><p key={i} className="mt-2 text-sm">{h.changed_at} · {h.old_status??'—'} → {h.new_status}</p>):<p className="mt-2 text-sm">Chưa có bản ghi thay đổi trạng thái.</p>}
    </section>}
    <div className="mt-6 flex flex-wrap gap-3"><button type="button" className="btn-outline" onClick={()=>setRevision(n=>n+1)}>Đọc lại</button><NativeLink path="/customer" className="btn-outline">Quản lý đơn hàng · Flask</NativeLink><Link to="/catalog" className="btn-primary">Về danh mục</Link></div>
    <p className="mt-4 text-xs">Đọc trực tiếp API có kiểm tra quyền sở hữu. Thanh toán và hủy đơn trong React chưa tích hợp.</p>
  </div>;
}
