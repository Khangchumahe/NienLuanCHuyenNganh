import {useEffect,useRef,useState} from 'react';
import QRCode from 'qrcode';
import {CircleCheck,Wallet} from 'lucide-react';
import {useAuth} from '../context/AuthContext';
import {formatVnd,isProductId} from '../lib/catalogApi';
import {readOrder} from '../lib/checkoutApi';
import {paySample,pendingPayment,readSamples} from '../lib/paymentApi';
import {Link,navigate} from '../lib/router';

export default function MomoCheckout({params}){
  const {user}=useAuth();
  if(!isProductId(params.id))return <p className="shell py-10">Mã đơn hàng không hợp lệ.</p>;
  return <WalletCheckout key={user.id+':'+params.id} id={Number(params.id)}/>;
}

function WalletCheckout({id}){
  const {csrfToken,busy:authBusy}=useAuth();
  const orderPath='/order/'+id;
  const [view,setView]=useState(null);
  const [otp,setOtp]=useState('');
  const [error,setError]=useState('');
  const [busy,setBusy]=useState(false);
  const [step,setStep]=useState('login');
  const [demoCode,setDemoCode]=useState('');
  const confirmed=step==='success';
  const [needsCheck,setNeedsCheck]=useState(false);
  const lock=useRef(false);

  useEffect(()=>{
    const controller=new AbortController();
    async function load(){
      const data=await readOrder(id,{signal:controller.signal});
      let wallet=null;
      let qrImage=null;
      if(!data.gateway && pendingPayment(data)){
        const samples=await readSamples({signal:controller.signal});
        wallet=samples.find(item=>item.id==='momo_wallet');
        if(!wallet)throw Error('Ví MoMo mẫu hiện chưa khả dụng.');
        const payload=[
          'AURA Fashion | MoMo mô phỏng',
          'Đơn: '+data.order.order_code,
          'Số tiền: '+formatVnd(data.order.total_amount),
          'OTP thử nghiệm: '+wallet.otp,
        ].join('\n');
        qrImage=await QRCode.toDataURL(payload,{width:320,margin:4,errorCorrectionLevel:'M'});
      }
      if(!controller.signal.aborted)setView({data,wallet,qrImage});
    }
    load().catch(e=>{if(!controller.signal.aborted)setError(e.message);});
    return ()=>controller.abort();
  },[id]);

  useEffect(()=>{
    if(!confirmed)return;
    const timer=setTimeout(()=>navigate(orderPath,{replace:true}),5000);
    return ()=>clearTimeout(timer);
  },[confirmed,orderPath]);

  async function submit(event){
    event.preventDefault();
    if(lock.current||authBusy||!csrfToken||needsCheck||step!=='confirm'||!view?.wallet)return;
    lock.current=true;
    setBusy(true);
    setError('');
    try{
      const {data,wallet}=view;
      await paySample(data,[wallet],wallet.id,otp,csrfToken);
      setStep('success');
    }catch(e){
      setError(e.message);
      setNeedsCheck(Boolean(e.uncertain));
    }finally{
      setOtp('');
      setBusy(false);
      lock.current=false;
    }
  }

  const order=view?.data.order;
  const title=confirmed?'Thanh toán thành công':step==='login'?'Đăng nhập ví thử nghiệm':'Xác nhận thanh toán';
  function enterDemo(event){
    event.preventDefault();
    if(demoCode.trim()!=='AURA-DEMO'){
      setError('Nhập mã đăng nhập mẫu AURA-DEMO để tiếp tục.');
      return;
    }
    setDemoCode('');
    setError('');
    setStep('confirm');
  }
  return <main className="shell max-w-5xl py-10">
    <section className="card grid overflow-hidden md:grid-cols-[15rem_minmax(0,1fr)]">
      <aside className="space-y-6 bg-stone-900 p-6 text-white sm:p-8">
        <p className="display text-2xl">AURA Fashion</p>
        {order&&<dl className="space-y-5">
          <div><dt className="text-sm text-stone-300">Giá trị đơn hàng</dt><dd className="mt-1 text-2xl font-semibold">{formatVnd(order.total_amount)}</dd></div>
          <div><dt className="text-sm text-stone-300">Mã đơn</dt><dd className="mt-1 break-all font-mono text-sm">{order.order_code}</dd></div>
        </dl>}
      </aside>
      <div className="space-y-5 p-6 sm:p-8">
        <p className="flex items-center gap-2 text-sm font-semibold text-rose-900"><Wallet size={18}/> Ví MoMo mô phỏng · AURA Sandbox</p>
        <h1 className="display text-3xl">{view?.wallet?title:'Thông tin giao dịch'}</h1>
        {confirmed?<div role="status"><CircleCheck size={42} className="mb-3 text-green-700"/><p>AURA đã ghi nhận thanh toán. Bạn sẽ trở về đơn hàng sau 5 giây.</p></div>:
          view?.wallet&&step==='login'?<form className="max-w-md space-y-4" onSubmit={enterDemo}>
            <p className="text-sm">Tài khoản ví mẫu <strong>{view.wallet.phone}</strong></p>
            <label className="block">Mã đăng nhập demo
              <input className="field mt-1 block" value={demoCode} onChange={e=>setDemoCode(e.target.value)} autoComplete="off" maxLength={12} required aria-describedby="wallet-demo-help"/>
            </label>
            <p id="wallet-demo-help" className="text-sm text-stone-600">Nhập <strong>AURA-DEMO</strong> để dùng ví thử nghiệm của đồ án.</p>
            <button className="btn-primary">Tiếp tục</button>
          </form>:
          view?.wallet?<div className="grid items-center gap-6 sm:grid-cols-2">
            <figure className="rounded-xl border border-rose-200 bg-white p-4 text-center">
              <h2 className="font-semibold text-rose-900">Quét mã QR thử nghiệm</h2>
              <img className="mx-auto w-full max-w-64" width="320" height="320" src={view.qrImage} alt={'Mã QR mô phỏng cho đơn '+order.order_code}/>
              <figcaption className="text-sm text-stone-600">Dùng camera điện thoại để đọc mã đơn, số tiền và OTP mẫu.</figcaption>
            </figure>
            <form onSubmit={submit} className="space-y-4">
            <p className="text-sm">Số ví thử nghiệm <strong>{view.wallet.phone}</strong></p>
            <label className="block">Mã xác nhận thử nghiệm
              <input className="field mt-1 max-w-xs" inputMode="numeric" autoComplete="off" maxLength={6}
                value={otp} disabled={busy||needsCheck} onChange={e=>setOtp(e.target.value.replace(/\D/g,''))}/>
            </label>
            <p className="text-sm text-stone-600">Dùng mã mẫu <strong>{view.wallet.otp}</strong> để thử thanh toán.</p>
            <button className="btn-primary" disabled={busy||authBusy||!csrfToken||needsCheck||otp.length!==6}>{busy?'Đang xác nhận…':'Xác nhận thanh toán'}</button>
          </form></div>:order?<p>Trạng thái đơn hàng: {order.status}. Vui lòng xem chi tiết đơn hàng.</p>:!error&&<p role="status">Đang tải giao dịch…</p>}
        {error&&<p role="alert" className="text-red-800">{error}</p>}
        <Link className="inline-block text-sm underline" to={orderPath}>Về chi tiết đơn hàng</Link>
      </div>
    </section>
  </main>;
}
