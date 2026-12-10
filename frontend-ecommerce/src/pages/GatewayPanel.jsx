import {useEffect,useRef,useState} from 'react';
import {readGateway,startGateway,reconcileGateway,sandboxUrl} from '../lib/gatewayApi';
import {formatVnd} from '../lib/catalogApi';
const names={momo:'MoMo',zalopay:'ZaloPay',vnpay:'VNPay'};
export default function GatewayPanel({order,csrfToken,authBusy,onBusy,onReload,onResult}){
  const id=order.id;
  const [state,setState]=useState(null),[revision,setRevision]=useState(0),[busy,setBusy]=useState(false),[notice,setNotice]=useState('');
  const lock=useRef(false);
  useEffect(()=>{
    let active=true;const controller=new AbortController();
    readGateway(id,{signal:controller.signal}).then(data=>{if(active)setState({id,revision,data});}).catch(e=>{if(active)setState({id,revision,error:e.message});});
    return()=>{active=false;controller.abort();};
  },[id,revision]);
  const current=state?.id===id&&state?.revision===revision?state:null;
  const gateway=current?.data?.gateway;
  const disabled=busy||authBusy||!csrfToken;
  async function run(provider){
    if(disabled||lock.current)return;
    if(provider&&!window.confirm('Tạo giao dịch trên sandbox '+names[provider]+'? Đơn sẽ được khóa để tránh thanh toán trùng; không thể hủy bằng bộ mô phỏng.'))return;
    lock.current=true;setBusy(true);onBusy(true);setNotice('');
    try{
      if(provider){
        const {gateway:attempt}=await startGateway(id,provider,csrfToken);
        if ((provider === 'momo' || provider === 'vnpay') && attempt?.provider === provider && attempt.state === 'OPEN') {
          const url = sandboxUrl(provider, attempt.pay_url);
          if(url)window.location.assign(url);
        }
      }
      else {const r=await reconcileGateway(id,csrfToken);onResult(r.verified ? 'Thanh toán thành công.' : r.failed ? 'Thanh toán thất bại. Đơn đã hủy và số lượng tồn kho đã được hoàn.' : 'Đang chờ nhà cung cấp xác nhận kết quả.');}
    }catch(e){setNotice(e.message);onResult(e.message);}
    finally{lock.current=false;setBusy(false);onBusy(false);setRevision(n=>n+1);onReload();}
  }
  if(!current || (!current.error && !gateway && !current.data.available.length)) return null;
  return <section className="card mt-6 p-5 sm:p-6" aria-label="Thanh toán trực tuyến (thử nghiệm)">
    <h2 className="display text-2xl">Cổng thanh toán sandbox chính thức</h2>
    <p className="mt-2 text-sm">Chỉ sử dụng tài khoản thử nghiệm, không dùng tiền thật.</p>
    {!current?<p role="status" className="mt-3 text-sm">Đang kiểm tra cấu hình sandbox…</p>:current.error?<p role="alert" className="mt-3 text-red-800">{current.error}</p>:gateway?<>
      <p className="mt-4 font-semibold">{names[gateway.provider]} Sandbox · {formatVnd(gateway.amount)}</p>
      <p className="mt-2 text-sm">Trạng thái giao dịch: {gateway.state}.</p>
      {gateway.qr_image&&gateway.state==='OPEN'&&<div className="mt-4 max-w-xs rounded border bg-white p-3"><img className="w-full" src={gateway.qr_image} alt={'QR thanh toán sandbox '+names[gateway.provider]}/><p className="text-xs mt-2">Quét bằng ứng dụng thử nghiệm của nhà cung cấp.</p></div>}
      {gateway.provider!=='vnpay'&&gateway.state==='OPEN'&&!gateway.qr_image&&<p className="mt-3 text-sm">Mã QR chưa khả dụng. Vui lòng mở trang thanh toán.</p>}
      {gateway.pay_url&&gateway.state==='OPEN'&&<a className="btn-primary mt-4 inline-flex" href={gateway.pay_url} rel="noreferrer">Chuyển đến {names[gateway.provider]} Sandbox</a>}
      <p className="mt-3 text-sm">Sau khi thanh toán, quay lại để kiểm tra kết quả.</p>
      {['CREATING','OPEN','UNKNOWN'].includes(gateway.state)&&<button type="button" className="btn-outline mt-3" disabled={disabled} onClick={()=>run(null)}>Kiểm tra kết quả sandbox</button>}
    </>:current.data.available.length?<div className="mt-4 flex flex-wrap gap-3">{current.data.available.map(p=><button key={p} type="button" className={'btn-primary '+(p==='momo'?'!bg-[#a50064]':'!bg-[#0068ff]')} disabled={disabled} onClick={()=>run(p)}>{p === 'vnpay' ? 'Thanh toán' : 'Tạo QR / thanh toán'} {names[p]} Sandbox</button>)}</div>:<p className="mt-3 text-sm text-stone-600">Cổng thanh toán chưa khả dụng.</p>}
    {notice&&<p role="status" className="mt-3 text-sm">{notice}</p>}
    <button className="btn-outline mt-3" type="button" disabled={disabled} onClick={()=>setRevision(n=>n+1)}>Tải lại</button>
  </section>;
}
