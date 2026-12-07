import {useEffect,useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {readCustomerOrders} from '../lib/checkoutApi';
import {formatVnd} from '../lib/catalogApi';
import {Link} from '../lib/router';

const labels={PENDING_PAYMENT:'Chờ thanh toán',PAID:'Đã thanh toán',PROCESSING:'Đang xử lý',SHIPPING:'Đang giao',DELIVERED:'Đã giao',CANCELLED:'Đã hủy'};
export default function CustomerOrders(){
  const {user}=useAuth();
  const [revision,setRevision]=useState(0);
  const [state,setState]=useState(null);
  const uid=user?.id;
  const role=user?.role;
  useEffect(()=>{
    if(role!=='CUSTOMER'||!uid)return;
    let active=true;
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),15000);
    readCustomerOrders({signal:controller.signal}).then(orders=>{
      if(active)setState({uid,revision,orders});
    }).catch(err=>{
      if(active)setState({uid,revision,error:err.message});
    }).finally(()=>clearTimeout(timer));
    return()=>{active=false;clearTimeout(timer);controller.abort();};
  },[uid,role,revision]);
  const current=state?.uid===uid&&state?.revision===revision?state:null;
  return <div className="shell py-10">
    <h1 className="display text-4xl">Đơn hàng của tôi</h1>
    <p className="mt-3 text-sm text-stone-600">Danh sách đơn thuộc tài khoản hiện tại, mới nhất trước. Trạng thái và số tiền do Flask cung cấp.</p>
    {role!=='CUSTOMER'?<p role="alert" className="mt-5">Chỉ dành cho CUSTOMER.</p>:<>
      <div className="mt-5 flex flex-wrap gap-3"><button type="button" className="btn-outline" disabled={!current} onClick={()=>setRevision(n=>n+1)}>Cập nhật đơn hàng</button><Link to="/catalog" className="btn-outline">Tiếp tục mua sắm</Link></div>
      {!current?<p role="status" className="mt-6">Đang tải đơn hàng…</p>:current.error?<p role="alert" className="mt-6 text-red-800">{current.error}</p>:current.orders.length===0?<section className="card mt-6 p-6"><p>Bạn chưa có đơn hàng.</p><Link to="/catalog" className="btn-primary mt-4 inline-flex">Xem sản phẩm</Link></section>:<>
        <p className="mt-6 text-sm">{current.orders.length} đơn hàng</p>
        <section aria-label="Danh sách đơn hàng" className="mt-3 grid gap-4">
          {current.orders.map(o=><article key={o.id} className="card p-5">
            <div className="flex flex-wrap items-start justify-between gap-4"><div><h2 className="font-semibold">{o.order_code}</h2><p className="mt-1 text-xs text-stone-600">Ngày tạo (theo backend): {o.created_at}</p></div><p className="font-semibold">{formatVnd(o.total_amount)}</p></div>
            <p className="mt-3 text-sm">Trạng thái: {o.status}{labels[o.status]?' · '+labels[o.status]:''}</p>
            <Link to={'/order/'+o.id} className="btn-outline mt-4 inline-flex">{o.status==='PENDING_PAYMENT'?'Xem đơn, thanh toán hoặc hủy':'Xem chi tiết đơn'}</Link>
          </article>)}
        </section>
      </>}
    </>}
  </div>;
}
