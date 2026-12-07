import {useEffect,useRef,useState} from 'react';
import {pendingPayment,readSamples,paySample,cancelPending} from '../lib/paymentApi';
import {formatVnd} from '../lib/catalogApi';

export default function PaymentPanel({data,csrfToken,authBusy,onReload,onBusy,onResult}){
  const [samples,setSamples]=useState([]);
  const [selected,setSelected]=useState('');
  const [otp,setOtp]=useState('');
  const [loading,setLoading]=useState(true);
  const [sampleError,setSampleError]=useState('');
  const [retry,setRetry]=useState(0);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const lock=useRef(false);
  const pending=pendingPayment(data);
  const sample=samples.find(s=>s.id===selected);
  useEffect(()=>{
    if(!pending)return;
    let active=true;const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),15000);
    setLoading(true);setSamples([]);setSelected('');setSampleError('');
    readSamples({signal:controller.signal}).then(s=>{if(active){setSamples(s);setLoading(false);}}).catch(e=>{if(active){setSampleError(e.message);setLoading(false);}}).finally(()=>clearTimeout(timer));
    return()=>{active=false;clearTimeout(timer);controller.abort();};
  },[pending?.transactionCode,retry]);
  async function run(kind){
    if(lock.current||authBusy||!csrfToken)return;
    if(kind==='pay'&&(!pending||!sample||!/^\d{6}$/.test(otp)))return;
    if(kind==='cancel'&&!window.confirm('Hủy đơn đang chờ thanh toán? Backend sẽ hoàn tồn kho nếu hủy thành công.'))return;
    lock.current=true;setBusy(true);onBusy(true);setError('');
    try{
      if(kind==='pay')await paySample(data,samples,selected,otp,csrfToken);
      else await cancelPending(data,csrfToken);
      onResult(kind==='pay'?'API đã nhận thanh toán. Kiểm tra trạng thái đơn bên dưới.':'API đã xác nhận hủy. Kiểm tra trạng thái đơn bên dưới.');
    }catch(e){
      const message=e.code==='INSUFFICIENT_FUNDS'?'Thẻ mẫu bị từ chối. Đơn chưa tự hủy hoặc hoàn kho. '+e.message:e.message;
      setError(message);onResult(message+(e.uncertain?' Kết quả chưa xác định; cần đọc lại.':''));
    }finally{
      setOtp('');lock.current=false;setBusy(false);onBusy(false);
      // Always fetch authoritative status, including after rejection or timeout.
      onReload();
    }
  }
  return <section className="card mt-6 p-6">
    <h2 className="display text-2xl">Thanh toán mô phỏng</h2>
    <p className="mt-3 text-sm text-stone-600">Chỉ dùng phương thức mẫu từ Flask. Không nhập số thẻ, ví, CVV hay OTP thật. Không gọi cổng thanh toán bên ngoài.</p>
    {!pending?<p role="alert" className="mt-4 text-sm text-red-800">Chưa có mã giao dịch chờ thanh toán hợp lệ từ API. Không thể thanh toán. Hãy kiểm tra phiên bản Flask và đọc lại đơn.</p>:<>
      <p className="mt-3 text-sm">Giao dịch: {pending.transactionCode} · {formatVnd(pending.amount)}</p>
      {loading&&<p role="status" className="mt-3">Đang tải phương thức mẫu…</p>}
      {sampleError&&<div role="alert" className="mt-3 text-red-800">{sampleError}<button type="button" className="ml-3 underline" onClick={()=>setRetry(n=>n+1)}>Thử lại</button></div>}
      {samples.length>0&&<form className="mt-4 space-y-4" onSubmit={e=>{e.preventDefault();run('pay');}}>
        <label className="block text-sm">Phương thức mẫu<select className="field mt-1" value={selected} disabled={busy} required onChange={e=>{setSelected(e.target.value);setOtp('');}}><option value="">Chọn phương thức</option>{samples.map(s=><option key={s.id} value={s.id}>{s.label}{s.behavior==='INSUFFICIENT_FUNDS'?' · Kịch bản từ chối':''}</option>)}</select></label>
        {sample&&<div className="rounded-lg bg-stone-100 p-3 text-sm"><p>{sample.description}</p><p className="mt-2">OTP thử nghiệm do backend cung cấp: <strong>{sample.otp}</strong></p></div>}
        <label className="block text-sm">OTP thử nghiệm<input className="field mt-1" inputMode="numeric" autoComplete="off" maxLength={6} value={otp} disabled={busy||!sample} onChange={e=>setOtp(e.target.value.replace(/\D/g,''))}/></label>
        <button type="submit" className="btn-primary" disabled={busy||authBusy||!csrfToken||!sample||!/^\d{6}$/.test(otp)}>{busy?'Đang xử lý…':'Xác nhận thanh toán mô phỏng'}</button>
      </form>}
    </>}
    {error&&<p role="alert" className="mt-3 text-red-800">{error}</p>}
    <button type="button" disabled={busy||authBusy||!csrfToken} onClick={()=>run('cancel')} className="btn-outline mt-5">Hủy đơn chờ thanh toán</button>
  </section>;
}
