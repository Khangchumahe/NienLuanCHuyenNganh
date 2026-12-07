import {useRef,useState} from 'react';
import {Link} from '../lib/router';
import {useAuth} from '../context/AuthContext';
import {useStore} from '../context/StoreContext';
import {useCatalog} from '../lib/useCatalog';
import {fetchCatalog,formatVnd} from '../lib/catalogApi';
import {quoteCart} from '../lib/cart';
import {checkoutBody,verifyQuote,createCheckout,beginAttempt,finishAttempt,hasAttempt,acknowledgeAttempt,attemptInFlight} from '../lib/checkoutApi';

export default function CheckoutPage(){
  const {user,csrfToken,busy:authBusy}=useAuth();
  const {cart,consumeCheckout}=useStore();
  const resource=useCatalog(cart.length&&user?.role==='CUSTOMER'?'/api/products':null);
  const [name,setName]=useState(user?.name??'');
  const [phone,setPhone]=useState(user?.phone??'');
  const [address,setAddress]=useState('');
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
      const fresh=await fetchCatalog('/api/products',AbortSignal.timeout(15000));
      verifyQuote(snapshot,quote,fresh);
      beginAttempt(window.localStorage);started=true;setBlocked(true);
      const created=await createCheckout(body,csrfToken);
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
  function acknowledge(){
    if(!window.confirm('Bạn đã kiểm tra Đơn hàng của tôi bằng đúng tài khoản đã tạo đơn, đối chiếu đơn vừa gửi và chắc chắn muốn mở khóa để đặt một đơn mới?'))return;
    try{acknowledgeAttempt(window.localStorage);setBlocked(false);setError('');setConfirmed(false);resource.reload();}
    catch(err){setError(err.message);}
  }
  if(user?.role!=='CUSTOMER')return <div className="shell py-12"><h1 className="display text-3xl">Chỉ tài khoản CUSTOMER được đặt hàng</h1><Link to="/catalog" className="btn-outline mt-4">Về danh mục</Link></div>;
  return <div className="shell py-10">
    <h1 className="display text-4xl">Tạo đơn hàng thử nghiệm</h1>
    <p className="mt-3 text-sm text-stone-600">UI.5.2 · Tạo đơn thật trong SQLite, thanh toán mô phỏng. Không thanh toán thật. Không sử dụng thông tin cá nhân thật.</p>
    {receipt?<section className="card mt-6 max-w-2xl p-6">
      <h2 className="display text-2xl">Backend đã xác nhận tạo đơn</h2>
      <dl className="mt-4 space-y-2 text-sm"><div><dt>Mã đơn</dt><dd className="font-semibold">{receipt.orderCode}</dd></div><div><dt>Mã giao dịch</dt><dd>{receipt.transactionCode}</dd></div><div><dt>Số tiền từ backend</dt><dd className="font-semibold">{formatVnd(receipt.total)}</dd></div><div><dt>Trạng thái lúc tạo</dt><dd>{receipt.status} · Chưa thanh toán</dd></div></dl>
      <p className="mt-4 text-sm">Các sản phẩm vừa đặt đã chuyển khỏi giỏ sang đơn chờ thanh toán và được giữ tồn kho. Bạn có thể tiếp tục mua sắm rồi quay lại Đơn hàng của tôi để thanh toán hoặc hủy.</p>
      <div className="mt-5 flex flex-wrap gap-3"><Link to={'/order/'+receipt.orderId} className="btn-primary">Xem đơn và thanh toán mô phỏng</Link><Link to="/order" className="btn-outline">Đơn hàng của tôi</Link></div>
    </section>:null}
    {blocked&&<section className="card mt-6 border-amber-400 p-5 text-sm" role="alert"><p className="font-semibold">Có một lần tạo đơn chưa đối chiếu hoặc đang xử lý.</p><p className="mt-2">Không gửi lại tự động. Hãy xem đơn hàng bằng đúng tài khoản đã tạo đơn trước khi mở khóa. Không có bảo đảm idempotency từ backend.</p><div className="mt-4 flex flex-wrap gap-3"><Link to="/order" className="btn-outline">Kiểm tra đơn hàng của tôi</Link><button type="button" disabled={busy||attemptInFlight()} onClick={acknowledge} className="btn-outline">Đã đối chiếu, mở khóa đặt đơn mới</button></div></section>}
    {error&&<p role="alert" className="mt-4 text-sm text-red-800">{error}{blocked?' Kết quả có thể chưa xác định; không gửi lại.':''}</p>}
    {!receipt&&!cart.length?<p className="mt-6">Giỏ hàng trống. <Link to="/catalog" className="underline">Xem sản phẩm</Link></p>:null}
    {!receipt&&cart.length>0&&<form onSubmit={submit} className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <section className="card space-y-4 p-6">
        <h2 className="display text-2xl">Thông tin người nhận</h2>
        <label className="block text-sm">Họ tên<input className="field mt-1" value={name} required minLength={2} maxLength={120} disabled={busy} onChange={e=>{setName(e.target.value);setConfirmed(false);}}/></label>
        <label className="block text-sm">Điện thoại thử nghiệm<input className="field mt-1" type="tel" value={phone} required maxLength={30} disabled={busy} onChange={e=>{setPhone(e.target.value);setConfirmed(false);}}/></label>
        <label className="block text-sm">Địa chỉ thử nghiệm<textarea className="field mt-1" value={address} required minLength={5} maxLength={300} disabled={busy} onChange={e=>{setAddress(e.target.value);setConfirmed(false);}}/></label>
        <p className="text-sm">Phương thức: VIRTUAL_SANDBOX (mô phỏng, chưa thanh toán).</p>
        <label className="flex items-start gap-3 text-sm"><input type="checkbox" checked={confirmed} disabled={busy||blocked} onChange={e=>setConfirmed(e.target.checked)} className="mt-1"/><span>Tôi xác nhận tạo đơn thử nghiệm; backend sẽ tính lại giá, giữ tồn kho ngay khi tạo đơn và chuyển các sản phẩm đã đặt khỏi giỏ. Không có khoản tiền thật bị thu.</span></label>
      </section>
      <aside className="card h-fit p-6">
        <h2 className="display text-2xl">Xác nhận giỏ</h2>
        {resource.loading&&<p role="status" className="mt-3">Đang xác nhận giá và tồn kho…</p>}
        {resource.error&&<p role="alert" className="mt-3 text-red-800">{resource.error}</p>}
        {quote?.items.map(it=><div key={it.variant_id} className="mt-3 border-b border-stone-200 pb-2 text-sm"><p>{it.product?.name??'Sản phẩm '+it.product_id}</p><p>{it.variant?.sku??it.variant_id} · SL {it.quantity} · {formatVnd(it.subtotal)}</p>{it.issue&&<p className="text-red-800">{it.issue}</p>}</div>)}
        <p className="mt-4 font-semibold">Tạm tính: {formatVnd(quote?.total)}</p>
        <p className="mt-2 text-xs">Số tiền cuối cùng do backend xác nhận, không gửi giá từ trình duyệt.</p>
        <button type="button" disabled={busy} onClick={()=>{setConfirmed(false);resource.reload();}} className="btn-outline mt-4 w-full">Cập nhật giá và tồn kho</button>
        <button type="submit" disabled={busy||blocked||authBusy||!csrfToken||!confirmed||!quote?.valid||!cart.length} className="btn-primary mt-3 w-full">{busy?'Đang xử lý, không gửi lại…':'Xác nhận tạo đơn'}</button>
        <Link to="/cart" className="mt-4 block text-sm underline">Về giỏ hàng</Link>
      </aside>
    </form>}
  </div>;
}
