import {useEffect,useRef,useState} from 'react';
import {readGateway,startGateway,reconcileGateway} from '../lib/gatewayApi';
import {formatVnd} from '../lib/catalogApi';
const names={momo:'MoMo',zalopay:'ZaloPay'};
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
      if(provider)await startGateway(id,provider,csrfToken);
      else {const r=await reconcileGateway(id,csrfToken);onResult(r.verified?'Backend đã xác minh giao dịch.':'Chưa có xác nhận thành công từ nhà cung cấp.');}
    }catch(e){setNotice(e.message);onResult(e.message);}
    finally{lock.current=false;setBusy(false);onBusy(false);setRevision(n=>n+1);onReload();}
  }
  return <section className="card mt-6 p-5 sm:p-6" aria-label="Cổng thanh toán sandbox chính thức">
    <h2 className="display text-2xl">Cổng thanh toán sandbox chính thức</h2>
    <p className="mt-2 text-sm">QR và trang thanh toán do nhà cung cấp cấp. Chỉ dùng tài khoản/ứng dụng test, không dùng tiền hoặc ví thật.</p>
    {!current?<p role="status" className="mt-3 text-sm">Đang kiểm tra cấu hình sandbox…</p>:current.error?<p role="alert" className="mt-3 text-red-800">{current.error}</p>:gateway?<>
      <p className="mt-4 font-semibold">{names[gateway.provider]} Sandbox · {formatVnd(gateway.amount)}</p>
      <p className="mt-2 text-sm">Trạng thái đối soát: {gateway.state}. Không chuyển PAID chỉ vì trình duyệt quay về.</p>
      {gateway.qr_image&&gateway.state==='OPEN'&&<div className="mt-4 max-w-xs rounded border bg-white p-3"><img className="w-full" src={gateway.qr_image} alt={'QR thanh toán sandbox '+names[gateway.provider]}/><p className="text-xs mt-2">Quét bằng ứng dụng thử nghiệm của nhà cung cấp.</p></div>}
      {gateway.state==='OPEN'&&!gateway.qr_image&&<p className="mt-3 text-sm">Chưa có QR khả dụng. Nếu cổng đã được cấu hình, mở trang thanh toán riêng; nếu cấu hình merchant thay đổi, hãy khôi phục cấu hình ban đầu để đối soát.</p>}
      {gateway.pay_url&&gateway.state==='OPEN'&&<a className="btn-primary mt-4 inline-flex" href={gateway.pay_url} rel="noreferrer">Chuyển đến {names[gateway.provider]} Sandbox</a>}
      <p className="mt-3 text-sm">Sau khi thanh toán trên cổng thử nghiệm, quay lại đây và kiểm tra kết quả. Đơn được khóa cho đến khi xác minh; không hủy/hoàn tiền nội bộ.</p>
      {gateway.state!=='VERIFIED'&&<button type="button" className="btn-outline mt-3" disabled={disabled} onClick={()=>run(null)}>Kiểm tra kết quả sandbox</button>}
    </>:current.data.available.length?<div className="mt-4 flex flex-wrap gap-3">{current.data.available.map(p=><button key={p} type="button" className={'btn-primary '+(p==='momo'?'!bg-[#a50064]':'!bg-[#0068ff]')} disabled={disabled} onClick={()=>run(p)}>Tạo QR / thanh toán {names[p]} Sandbox</button>)}</div>:<p className="mt-3 text-sm text-stone-600">Chưa cấu hình merchant sandbox chính thức. Bộ mô phỏng nội bộ vẫn dùng được.</p>}
    {notice&&<p role="status" className="mt-3 text-sm">{notice}</p>}
    <button className="btn-outline mt-3" type="button" disabled={disabled} onClick={()=>setRevision(n=>n+1)}>Tải lại cổng sandbox</button>
  </section>;
}
