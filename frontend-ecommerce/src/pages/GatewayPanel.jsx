import {useEffect,useRef,useState} from 'react';
import {readGateway,startGateway,reconcileGateway,gatewayView} from '../lib/gatewayApi';
import {formatVnd} from '../lib/catalogApi';

const methods=[['captureWallet','Ví MoMo'],['payWithATM','Thẻ ATM nội địa'],['payWithCC','Thẻ quốc tế']];
export default function GatewayPanel({order,csrfToken,authBusy,onBusy,onReload,onResult}){
  const id=order.id;
  const [state,setState]=useState(null),[revision,setRevision]=useState(0),[busy,setBusy]=useState(false),[notice,setNotice]=useState('');
  const [method,setMethod]=useState('captureWallet');
  const lock=useRef(false);
  useEffect(()=>{
    let active=true;const controller=new AbortController();
    readGateway(id,{signal:controller.signal}).then(data=>{if(active)setState({id,revision,data});}).catch(e=>{if(active)setState({id,revision,error:e.message});});
    return()=>{active=false;controller.abort();};
  },[id,revision]);
  const current=state?.id===id&&state?.revision===revision?state:null;
  const gateway=current?.data?.gateway;
  const disabled=busy||authBusy||!csrfToken;
  async function run(create){
    if(disabled||lock.current)return;
    lock.current=true;setBusy(true);onBusy(true);setNotice('');
    try{
      if(create){
        const result=await startGateway(id,'momo',csrfToken,{method});
        const g=gatewayView({available:['momo'],gateway:result.gateway}).gateway;
        if(g.state==='OPEN'&&g.pay_url){window.location.assign(g.pay_url);return;}
      }else{
        const r=await reconcileGateway(id,csrfToken);
        onResult(r.verified?'Thanh toán thành công.':r.result_code?({1001:'Số dư không đủ.',1005:'Giao dịch hết hạn.',1006:'Đã hủy thanh toán.',1010:'Thẻ bị khóa.',1011:'Thẻ hết hạn.'}[r.result_code]??'Thanh toán thất bại.'):'Chưa có kết quả thanh toán. Vui lòng kiểm tra lại.');
      }
    }catch(e){setNotice(e.message);onResult(e.message);}
    finally{lock.current=false;setBusy(false);onBusy(false);setRevision(n=>n+1);onReload();}
  }
  return <section className="card mt-6 p-5 sm:p-6" aria-label="Thanh toán">
    <h2 className="display text-2xl">{current?.data?.mode==='mock'?'Thanh toán thử nghiệm':'Thanh toán qua MoMo'}</h2>
    <p className="mt-2 text-sm text-stone-600">Không sử dụng tiền hoặc thông tin thanh toán thật.</p>
    {!current?<p role="status" className="mt-3">Đang tải…</p>:current.error?<p role="alert" className="mt-3 text-red-800">{current.error}</p>:gateway?<>
      {gateway.provider!=='momo'?<p className="mt-4">Đơn cũ đang chờ đối soát.</p>:<>
        <p className="mt-4 font-semibold">{formatVnd(gateway.amount)}</p>
        {gateway.result_code===1001?<p role="alert" className="mt-3 text-red-800">Số dư không đủ.</p>:<p className="mt-2 text-sm">Đang chờ xác nhận thanh toán.</p>}
        {gateway.qr_image&&gateway.state==='OPEN'&&<div className="mt-4 max-w-xs rounded border bg-white p-3"><img className="w-full" src={gateway.qr_image} alt="QR MoMo Sandbox"/></div>}
        {gateway.pay_url&&gateway.state==='OPEN'&&<a className="btn-primary mt-4 inline-flex !bg-[#a50064]" href={gateway.pay_url} rel="noreferrer">Tiếp tục thanh toán</a>}
      </>}
      {gateway.state!=='VERIFIED'&&!gateway.result_code&&<button type="button" className="btn-outline mt-3" disabled={disabled} onClick={()=>run(false)}>Kiểm tra kết quả</button>}
    </>:current.data.available.includes('momo')?<div className="mt-4 space-y-3">
      {methods.map(([value,label])=><label key={value} className="flex items-center gap-3 rounded-lg border p-3"><input type="radio" name="momo-method" checked={method===value} onChange={()=>setMethod(value)} disabled={disabled}/>{value==='captureWallet'&&current.data.mode==='mock'?'Ví điện tử mẫu':label}</label>)}
      <button type="button" className="btn-primary !bg-[#a50064]" disabled={disabled} onClick={()=>run(true)}>{busy?'Đang xử lý…':'Thanh toán '+formatVnd(order.total_amount)}</button>
    </div>:<p className="mt-4 text-sm">Cổng thanh toán hiện chưa khả dụng.</p>}
    {notice&&<p role="alert" className="mt-3 text-sm text-red-800">{notice}</p>}
    <button className="btn-outline mt-3" type="button" disabled={disabled} onClick={()=>setRevision(n=>n+1)}>Tải lại</button>
  </section>;
}
