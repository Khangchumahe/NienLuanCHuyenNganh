import {useEffect,useRef,useState} from 'react';
import {CreditCard,Wallet,ShieldCheck} from 'lucide-react';
import {pendingPayment,pendingPaymentIssue,readSamples,payEntered,enteredPaymentBody,cancelPending} from '../lib/paymentApi';
import {navigate} from '../lib/router';
import {formatVnd} from '../lib/catalogApi';

const empty=()=>({number:'',expiry:'',cvv:'',phone:'',otp:''});
export default function PaymentPanel({data,csrfToken,authBusy,onReload,onBusy,onResult}){
  const [samples,setSamples]=useState([]),[selected,setSelected]=useState(''),[fields,setFields]=useState(empty);
  const [loading,setLoading]=useState(true),[sampleError,setSampleError]=useState(''),[retry,setRetry]=useState(0);
  const [busy,setBusy]=useState(false),[error,setError]=useState('');
  const lock=useRef(false);
  const pending=pendingPayment(data);
  const sample=samples.find(s=>s.id===selected);
  useEffect(()=>{
    if(!pending)return;
    let active=true;const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),15000);
    setLoading(true);setSamples([]);setSelected('');setFields(empty());setSampleError('');
    readSamples({signal:controller.signal}).then(s=>{if(active){setSamples(s);setLoading(false);}}).catch(e=>{if(active){setSampleError(e.message);setLoading(false);}}).finally(()=>clearTimeout(timer));
    return()=>{active=false;clearTimeout(timer);controller.abort();};
  },[pending?.transactionCode,retry]);
  function update(k,value){setFields(old=>({...old,[k]:value}));setError('');}
  function chooseMethod(id){
    if(id==='momo_wallet'){
      navigate('/order/'+data.order.id+'/momo');
      return;
    }
    const method=samples.find(item=>item.id===id);
    setSelected(id);
    setFields({...empty(),phone:method?.type==='WALLET'?method.phone:''});
    setError('');
  }
  function fillSample(){
    if(!sample||busy)return;
    setFields({...empty(),...(sample.type==='WALLET'?{phone:sample.phone}:{number:sample.number,expiry:sample.expiry,cvv:sample.cvv})});setError('');
  }
  async function run(kind){
    if(lock.current||authBusy||!csrfToken)return;
    if(kind==='pay'){
      try{enteredPaymentBody(data,samples,selected,fields);}catch(e){setError(e.message);return;}
    }
    if(kind==='cancel'&&!window.confirm('Bạn có muốn hủy đơn hàng?'))return;
    lock.current=true;setBusy(true);onBusy(true);setError('');
    try{
      if(kind==='pay')await payEntered(data,samples,selected,fields,csrfToken);
      else await cancelPending(data,csrfToken);
      onResult(kind==='pay'?'Thanh toán mô phỏng thành công qua '+sample.label+'.':'Đã hủy đơn hàng.');
    }catch(e){
      const message=e.code==='INSUFFICIENT_FUNDS'?'Số dư không đủ. '+e.message:e.message;
      setError(message);onResult(message+(e.uncertain?' Kết quả chưa xác định; cần đọc lại.':''));
    }finally{
      setFields(empty());lock.current=false;setBusy(false);onBusy(false);onReload();
    }
  }
  const disabled=busy||authBusy||!csrfToken;
  return <section className="card mt-6 p-5 sm:p-6">
    <h2 className="display text-2xl">Thanh toán mô phỏng</h2>
    <div className="mt-3 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900"><ShieldCheck className="mt-0.5 size-5 shrink-0"/><p>Chỉ sử dụng dữ liệu mẫu. Không nhập thông tin thanh toán thật.</p></div>
    {!pending?<p role="alert" className="mt-4 text-sm text-red-800">{pendingPaymentIssue(data)}</p>:<>
      <div className="mt-4 rounded-lg bg-stone-100 p-4"><p className="text-xs text-stone-600">Giao dịch: {pending.transactionCode}</p><p className="mt-1 text-sm">Số tiền phải thanh toán</p><p className="text-2xl font-semibold">{formatVnd(pending.amount)}</p></div>
      {loading&&<p role="status" className="mt-3">Đang tải phương thức mẫu…</p>}
      {sampleError&&<div role="alert" className="mt-3 text-red-800">{sampleError}<button type="button" className="ml-3 underline" onClick={()=>setRetry(n=>n+1)}>Thử lại</button></div>}
      {samples.length>0&&<form autoComplete="off" className="mt-5 space-y-4" onSubmit={e=>{e.preventDefault();run('pay');}}>
        <fieldset>
          <legend className="font-semibold">Thanh toán nhanh bằng ví mô phỏng</legend>
          <div className="mt-2 flex flex-wrap gap-3">{samples.filter(item=>item.type==='WALLET').map(wallet=>
            <button key={wallet.id} type="button" aria-pressed={selected===wallet.id} disabled={disabled}
              className={selected===wallet.id?'btn-primary':'btn-outline'} onClick={()=>chooseMethod(wallet.id)}>
              {wallet.label}
            </button>
          )}</div>
        </fieldset>
        <label className="block text-sm">Phương thức mẫu<select aria-label="Phương thức mẫu" className="field mt-1" value={selected} disabled={disabled} required onChange={e=>chooseMethod(e.target.value)}><option value="">Chọn thẻ hoặc ví</option>{['CREDIT','ATM','WALLET'].map(t=><optgroup key={t} label={{CREDIT:'Thẻ quốc tế',ATM:'ATM nội địa / Napas',WALLET:'Ví điện tử'}[t]}>{samples.filter(s=>s.type===t).map(s=><option key={s.id} value={s.id}>{s.label}{s.behavior==='INSUFFICIENT_FUNDS'?' · Không đủ tiền':''}</option>)}</optgroup>)}</select></label>
        {sample&&<div className="grid gap-5 lg:grid-cols-2">
          <div className="rounded-xl border border-stone-200 p-4">
            <div className="mb-4 flex items-center gap-2">{sample.type==='WALLET'?<Wallet className="size-5"/>:<CreditCard className="size-5"/>}<h3 className="font-semibold">{sample.label}</h3></div>
            {sample.type==='WALLET'?<label className="block text-sm">Số điện thoại ví mẫu<input aria-label="Số điện thoại ví mẫu" required className="field mt-1" autoComplete="off" inputMode="tel" maxLength={16} value={fields.phone} disabled={disabled} onChange={e=>update('phone',e.target.value)}/></label>:<>
              <label className="block text-sm">Số thẻ mẫu<input aria-label="Số thẻ mẫu" required className="field mt-1" inputMode="numeric" autoComplete="off" maxLength={24} value={fields.number} disabled={disabled} onChange={e=>update('number',e.target.value)}/></label>
              <div className="mt-3 grid grid-cols-2 gap-3"><label className="block text-sm">Ngày hết hạn<input aria-label="Ngày hết hạn" required className="field mt-1" autoComplete="off" placeholder="MM/YY" maxLength={7} value={fields.expiry} disabled={disabled} onChange={e=>update('expiry',e.target.value)}/></label>
              {sample.type==='CREDIT'&&<label className="block text-sm">CVV mẫu<input aria-label="CVV mẫu" required type="password" className="field mt-1" inputMode="numeric" autoComplete="off" maxLength={4} value={fields.cvv} disabled={disabled} onChange={e=>update('cvv',e.target.value.replace(/\D/g,''))}/></label>}</div>
            </>}
            <label className="mt-4 block text-sm">OTP thử nghiệm<input aria-label="OTP thử nghiệm" required type="password" className="field mt-1" inputMode="numeric" autoComplete="off" maxLength={6} value={fields.otp} disabled={disabled} onChange={e=>update('otp',e.target.value.replace(/\D/g,''))}/></label>
          </div>
          <aside className="rounded-xl bg-stone-100 p-4 text-sm"><h3 className="font-semibold">Thông tin thanh toán mẫu</h3>
            <dl className="mt-3 space-y-2">{sample.type==='WALLET'?<div><dt className="text-xs text-stone-600">Số điện thoại ví</dt><dd className="font-mono">{sample.phone}</dd></div>:<>
              <div><dt className="text-xs text-stone-600">Số thẻ</dt><dd className="font-mono break-all">{sample.number}</dd></div>{sample.holder&&<div><dt className="text-xs text-stone-600">Tên chủ thẻ</dt><dd>{sample.holder}</dd></div>}
              <div><dt className="text-xs text-stone-600">Ngày hết hạn</dt><dd>{sample.expiry}</dd></div>{sample.type==='CREDIT'&&<div><dt className="text-xs text-stone-600">CVV</dt><dd>{sample.cvv}</dd></div>}
            </>}<div><dt className="text-xs text-stone-600">OTP thử nghiệm</dt><dd className="font-mono font-semibold">{sample.otp}</dd></div></dl>
            {sample.type==='WALLET'?<p className="mt-4">Số ví mẫu đã được điền. Nhập mã OTP ở trên rồi chọn Xác nhận thanh toán.</p>:<button type="button" className="btn-outline mt-4" disabled={disabled} onClick={fillSample}>Điền dữ liệu mẫu (không gồm OTP)</button>}
          </aside>
        </div>}
        <button type="submit" className="btn-primary" disabled={disabled||!sample||!/^\d{6}$/.test(fields.otp)}>{busy?'Đang xử lý…':'Xác nhận thanh toán'}</button>
      </form>}
    </>}
    {error&&<p role="alert" className="mt-3 text-red-800">{error}</p>}
    <button type="button" disabled={disabled} onClick={()=>run('cancel')} className="btn-outline mt-5">Hủy đơn chờ thanh toán</button>
  </section>;
}
