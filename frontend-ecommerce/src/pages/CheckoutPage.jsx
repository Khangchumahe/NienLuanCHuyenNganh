import {useRef,useState} from 'react';
import {Link} from '../lib/router';
import {useAuth} from '../context/AuthContext';
import {useStore} from '../context/StoreContext';
import {useCatalog} from '../lib/useCatalog';
import {fetchCatalog,formatVnd} from '../lib/catalogApi';
import {quoteCart} from '../lib/cart';
import {checkoutBody,verifyQuote,createCheckout,beginAttempt,finishAttempt,hasAttempt,acknowledgeAttempt,attemptInFlight} from '../lib/checkoutApi';

import {useRemote,RemoteStatus} from './ManageCommon';

export default function CheckoutPage(){
  const {user}=useAuth();
  const session=useRemote(user?.role==='CUSTOMER'?'/api/auth/me':null);
  const addresses=useRemote(user?.role==='CUSTOMER'?'/api/customer/addresses':null);
  if(user?.role==='CUSTOMER' && (!session.data || addresses.loading)) {
    return <div className="shell py-10"><RemoteStatus resource={session}/><RemoteStatus resource={addresses}/></div>;
  }
  const saved=addresses.data?.addresses ?? [];
  return <CheckoutForm key={user?.id} delivery={saved.find(row=>row.is_default) ?? session.data?.delivery}
    addresses={saved} addressResource={addresses}/>;
}

function CheckoutForm({delivery,addresses,addressResource}){
  const {user,csrfToken,busy:authBusy}=useAuth();
  const {cart,consumeCheckout}=useStore();
  const resource=useCatalog(cart.length&&user?.role==='CUSTOMER'?'/api/products':null);
  const [name,setName]=useState(delivery?.name??user?.name??'');
  const [phone,setPhone]=useState(delivery?.phone??user?.phone??'');
  const [address,setAddress]=useState(delivery?.address??'');
  const [addressId,setAddressId]=useState(String(delivery?.id ?? ''));
  const [coupon,setCoupon]=useState('');
  const [confirmed,setConfirmed]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [blocked,setBlocked]=useState(()=>hasAttempt(window.localStorage));
  const [receipt,setReceipt]=useState(null);
  const lock=useRef(false);
  const quote=resource.data?quoteCart(cart,resource.data):null;
  async function submit(ev){
    ev.preventDefault();
    if(lock.current||blocked||!confirmed||!quote?.valid||!cart.length||user?.role!=='CUSTOMER'||authBusy)return;
    lock.current=true;setBusy(true);setError('');
    let started=false;
    try{
      if(!csrfToken)throw Error('Thiếu CSRF token. Kiểm tra lại phiên.');
      const snapshot=cart.map(l=>({...l}));
      const body=checkoutBody({name,phone,address},snapshot);
      if(coupon.trim()) body.coupon_code=coupon.trim();
      const requestKey=crypto.randomUUID();
      const fresh=await fetchCatalog('/api/products',AbortSignal.timeout(15000));
      verifyQuote(snapshot,quote,fresh);
      beginAttempt(window.localStorage);started=true;setBlocked(true);
      const created=await createCheckout(body,csrfToken,{idempotencyKey:requestKey});
      setReceipt(created);
      // Server has confirmed creation: never retry this order automatically.
      // Persist the remaining cart before releasing the retry marker.
      const saved=consumeCheckout(snapshot);
      finishAttempt(window.localStorage,{uncertain:!saved});started=false;
      setBlocked(hasAttempt(window.localStorage));
    }catch(err){
      if(started)finishAttempt(window.localStorage,{uncertain:err.uncertain!==false});
      setBlocked(hasAttempt(window.localStorage));
      setError(err.message||'Không thể xác nhận kết quả đặt hàng.');
      resource.reload();
    }finally{lock.current=false;setBusy(false);setConfirmed(false);}
  }
  function selectAddress(id){
    setAddressId(id);
    const selected=addresses.find(row=>String(row.id)===id);
    setName(selected?.name ?? user.name);
    setPhone(selected?.phone ?? user.phone ?? '');
    setAddress(selected?.address ?? '');
    setConfirmed(false);
  }
  function acknowledge(){
    if(!window.confirm('Bạn đã kiểm tra Đơn hàng của tôi bằng đúng tài khoản đã tạo đơn, đối chiếu đơn vừa gửi và chắc chắn muốn mở khóa để đặt một đơn mới?'))return;
    try{acknowledgeAttempt(window.localStorage);setBlocked(false);setError('');setConfirmed(false);resource.reload();}
    catch(err){setError(err.message);}
  }
  if(user?.role!=='CUSTOMER')return <div className="shell py-12"><h1 className="display text-3xl">Chỉ tài khoản CUSTOMER được đặt hàng</h1><Link to="/catalog" className="btn-outline mt-4">Về danh mục</Link></div>;
  return <div className="shell py-10">
    <h1 className="display text-4xl">Thông tin đặt hàng</h1>
    {receipt?<section className="card mt-6 max-w-2xl p-6">
      <h2 className="display text-2xl">Đặt hàng thành công</h2>
      <dl className="mt-4 space-y-2 text-sm"><div><dt>Mã đơn</dt><dd className="font-semibold">{receipt.orderCode}</dd></div><div><dt>Mã giao dịch</dt><dd>{receipt.transactionCode}</dd></div><div><dt>Tổng tiền</dt><dd className="font-semibold">{formatVnd(receipt.total)}</dd></div><div><dt>Trạng thái lúc tạo</dt><dd>{receipt.status} · Chưa thanh toán</dd></div></dl>
      {receipt.couponCode && <p className="mt-2 text-sm">Coupon {receipt.couponCode} · Giảm {formatVnd(receipt.discount)}</p>}
      <p className="mt-4 text-sm">Các sản phẩm vừa đặt đã chuyển khỏi giỏ sang đơn chờ thanh toán và được giữ tồn kho. Bạn có thể tiếp tục mua sắm rồi quay lại Đơn hàng của tôi để thanh toán hoặc hủy.</p>
      <div className="mt-5 flex flex-wrap gap-3"><Link to={'/order/'+receipt.orderId} className="btn-primary">Tiếp tục thanh toán</Link><Link to="/order" className="btn-outline">Đơn hàng của tôi</Link></div>
    </section>:null}
    {blocked&&<section className="card mt-6 border-amber-400 p-5 text-sm" role="alert"><p className="font-semibold">Có một lần tạo đơn chưa đối chiếu hoặc đang xử lý.</p><p className="mt-2">Vui lòng kiểm tra đơn hàng trước khi đặt lại để tránh trùng đơn.</p><div className="mt-4 flex flex-wrap gap-3"><Link to="/order" className="btn-outline">Kiểm tra đơn hàng của tôi</Link><button type="button" disabled={busy||attemptInFlight()} onClick={acknowledge} className="btn-outline">Đã đối chiếu, mở khóa đặt đơn mới</button></div></section>}
    {error&&<p role="alert" className="mt-4 text-sm text-red-800">{error}{blocked?' Kết quả có thể chưa xác định; không gửi lại.':''}</p>}
    {!receipt&&!cart.length?<p className="mt-6">Giỏ hàng trống. <Link to="/catalog" className="underline">Xem sản phẩm</Link></p>:null}
    {!receipt&&cart.length>0&&<form onSubmit={submit} className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <section className="card space-y-4 p-6">
        <h2 className="display text-2xl">Thông tin người nhận</h2>
        {addressResource.error && <RemoteStatus resource={addressResource}/>}
        {addresses.length > 0 && <label className="block text-sm">Địa chỉ đã lưu
          <select className="field mt-1" value={addressId} disabled={busy} onChange={e=>selectAddress(e.target.value)}>
            <option value="">Nhập địa chỉ khác</option>
            {addresses.map(row=><option key={row.id} value={row.id}>{row.label} · {row.name}</option>)}
          </select>
        </label>}
        <Link to="/addresses" className="inline-block text-sm underline">Mở sổ địa chỉ</Link>
        <label className="block text-sm">Họ tên<input className="field mt-1" value={name} required minLength={2} maxLength={120} disabled={busy} onChange={e=>{setName(e.target.value);setConfirmed(false);}}/></label>
        <label className="block text-sm">Điện thoại<input className="field mt-1" type="tel" value={phone} required maxLength={30} disabled={busy} onChange={e=>{setPhone(e.target.value);setConfirmed(false);}}/></label>
        <div><label htmlFor="checkout-address" className="block text-sm">Địa chỉ</label><textarea id="checkout-address" className="field mt-1" value={address} required minLength={5} maxLength={300} disabled={busy} onChange={e=>{setAddress(e.target.value);setConfirmed(false);}}/></div>
        <p className="text-sm">Phương thức: VIRTUAL_SANDBOX (mô phỏng, chưa thanh toán).</p>
        <label className="flex items-start gap-3 text-sm"><input type="checkbox" checked={confirmed} disabled={busy||blocked} onChange={e=>setConfirmed(e.target.checked)} className="mt-1"/><span>Tôi xác nhận thông tin đặt hàng. Không thu tiền thật.</span></label>
      </section>
      <aside className="card h-fit p-6">
        <h2 className="display text-2xl">Xác nhận giỏ</h2>
        {resource.loading&&<p role="status" className="mt-3">Đang xác nhận giá và tồn kho…</p>}
        {resource.error&&<p role="alert" className="mt-3 text-red-800">{resource.error}</p>}
        {quote?.items.map(it=><div key={it.variant_id} className="mt-3 border-b border-stone-200 pb-2 text-sm"><p>{it.product?.name??'Sản phẩm '+it.product_id}</p><p>{it.variant?.sku??it.variant_id} · SL {it.quantity} · {formatVnd(it.subtotal)}</p>{it.issue&&<p className="text-red-800">{it.issue}</p>}</div>)}
        <p className="mt-4 font-semibold">Tạm tính: {formatVnd(quote?.total)}</p>
        <label className="mt-3 block text-sm">Mã coupon<input className="field mt-1" maxLength={32} value={coupon} disabled={busy}
          onChange={e=>{setCoupon(e.target.value);setConfirmed(false);}}/></label>
        {coupon.trim() && <p className="mt-2 text-sm">Mức giảm được tính khi tạo đơn và hiển thị trước khi thanh toán.</p>}
        <p className="mt-2 text-xs">Số tiền cuối cùng do backend xác nhận, không gửi giá từ trình duyệt.</p>
        <button type="button" disabled={busy} onClick={()=>{setConfirmed(false);resource.reload();}} className="btn-outline mt-4 w-full">Cập nhật giá và tồn kho</button>
        <button type="submit" disabled={busy||blocked||authBusy||!csrfToken||!confirmed||!quote?.valid||!cart.length} className="btn-primary mt-3 w-full">{busy?'Đang xử lý, không gửi lại…':'Xác nhận tạo đơn'}</button>
        <Link to="/cart" className="mt-4 block text-sm underline">Về giỏ hàng</Link>
      </aside>
    </form>}
  </div>;
}
