import {useEffect,useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {Link} from '../lib/router';
import {readCustomerOrders} from '../lib/checkoutApi';
import {formatVnd} from '../lib/catalogApi';

// Orders belong to the authenticated customer, not the browser cart.
// Never re-add reserved items or create another order on navigation.
export default function PendingOrders(){
  const {user,status}=useAuth();
  const uid=status==='authenticated'&&user?.role==='CUSTOMER'?user.id:null;
  const [state,setState]=useState(null),[revision,setRevision]=useState(0);
  useEffect(()=>{
    if(!uid)return;
    let active=true;const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),15000);
    readCustomerOrders({signal:controller.signal}).then(orders=>{
      if(active)setState({uid,revision,orders:orders.filter(o=>o.status==='PENDING_PAYMENT')});
    }).catch(e=>{if(active)setState({uid,revision,error:e.message});}).finally(()=>clearTimeout(timer));
    return()=>{active=false;clearTimeout(timer);controller.abort();};
  },[uid,revision]);
  if(!uid)return null;
  const current=state?.uid===uid&&state.revision===revision?state:null;
  return <section aria-label="Đơn đang chờ thanh toán" className="card mt-6 p-5">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="display text-2xl">Đơn đang chờ thanh toán</h2><Link to="/order" className="btn-outline">Xem tất cả đơn hàng</Link></div>
    <p className="mt-2 text-sm text-stone-600">Sản phẩm đã đặt được chuyển sang đơn hàng và giữ tồn kho, không còn nằm trong giỏ. Bạn có thể mua sắm tiếp rồi quay lại thanh toán; không cần tạo lại đơn.</p>
    {!current?<p role="status" className="mt-3 text-sm">Đang đọc các đơn chưa thanh toán…</p>:current.error?<div className="mt-3 text-sm text-red-800" role="alert">{current.error}<button type="button" className="ml-3 underline" onClick={()=>setRevision(n=>n+1)}>Thử lại danh sách đơn</button></div>:current.orders.length===0?<p className="mt-3 text-sm">Không có đơn đang chờ thanh toán.</p>:<div className="mt-3 divide-y divide-stone-200">{current.orders.map(o=><article key={o.id} className="flex flex-wrap items-center justify-between gap-3 py-3"><div><p className="font-semibold">{o.order_code}</p><p className="text-sm text-stone-600">{formatVnd(o.total_amount)} · Chờ thanh toán</p></div><Link to={'/order/'+o.id} className="btn-primary">Tiếp tục thanh toán</Link></article>)}</div>}
  </section>;
}
