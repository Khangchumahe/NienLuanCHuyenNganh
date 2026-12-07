import {useEffect,useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {readOrder} from '../lib/checkoutApi';
import {isProductId,formatVnd} from '../lib/catalogApi';
import {Link} from '../lib/router';
import PaymentPanel from './PaymentPanel';
import GatewayPanel from './GatewayPanel';
export default function CheckoutOrder({params}){
  const {user,csrfToken,busy:authBusy}=useAuth();
  const id=isProductId(params.id)?Number(params.id):null;
  const [revision,setRevision]=useState(0);
  const [state,setState]=useState(null);
  const [paymentBusy,setPaymentBusy]=useState(false);
  const [gatewayBusy,setGatewayBusy]=useState(false);
  const [notice,setNotice]=useState(null);
  const reload=()=>setRevision(n=>n+1);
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
      {current.data.order.status==='PENDING_PAYMENT'&&<div className="mt-4 rounded-lg border border-stone-200 bg-stone-50 p-3 text-sm"><p className="font-semibold">Đơn đã được lưu, bạn có thể thanh toán sau.</p><p className="mt-1">Hàng đã đặt được giữ kho trong đơn này, không còn trong giỏ. Rời trang không hủy đơn; mở Đơn hàng của tôi hoặc Giỏ hàng để tiếp tục khi đơn vẫn đang chờ thanh toán.</p><Link to="/catalog" className="mt-2 inline-block underline">Tiếp tục mua sắm</Link></div>}
      <h2 className="mt-5 font-semibold">Sản phẩm đã đặt</h2>
      {current.data.items.map(item=><div key={item.variant_id} className="mt-3 border-b pb-2 text-sm">{item.name} · {item.sku} · {item.color}/{item.size} · SL {item.quantity} · {formatVnd(item.subtotal)}</div>)}
      <h2 className="mt-5 font-semibold">Lịch sử trạng thái</h2>
      {current.data.history.length?current.data.history.map((h,i)=><p key={i} className="mt-2 text-sm">{h.changed_at} · {h.old_status??'—'} → {h.new_status}</p>):<p className="mt-2 text-sm">Chưa có bản ghi thay đổi trạng thái.</p>}
    </section>}
    {notice?.id===id&&notice?.uid===user?.id&&<p role="status" className="mt-4 text-sm">{notice.text}</p>}
    {current?.data?.order.status==='PENDING_PAYMENT'&&user?.role==='CUSTOMER'&&<GatewayPanel key={id+':'+user.id} order={current.data.order} csrfToken={csrfToken} authBusy={authBusy||paymentBusy} onBusy={setGatewayBusy} onReload={reload} onResult={text=>setNotice({id,uid:user.id,text})}/>}
    {current?.data?.order.status==='PENDING_PAYMENT'&&!current.data.gateway&&user?.role==='CUSTOMER'&&<PaymentPanel key={id+':'+user.id+':'+revision} data={current.data} csrfToken={csrfToken} authBusy={authBusy||gatewayBusy} onBusy={setPaymentBusy} onResult={text=>setNotice({id,uid:user.id,text})} onReload={reload}/>}
    <div className="mt-6 flex flex-wrap gap-3"><button type="button" className="btn-outline" disabled={paymentBusy||gatewayBusy} onClick={reload}>Đọc lại</button><Link to="/order" className="btn-outline">Đơn hàng của tôi</Link><Link to="/catalog" className="btn-primary">Về danh mục</Link></div>
    <p className="mt-4 text-xs">Trạng thái được đọc trực tiếp từ SQLite. Thanh toán và hủy qua API có kiểm tra quyền sở hữu; không tự cập nhật trạng thái tại React.</p>
  </div>;
}
