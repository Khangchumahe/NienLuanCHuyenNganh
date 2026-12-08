import {api} from './managementApi.js';
const providers=['momo','zalopay'];
export function sandboxUrl(provider,value,mode='momo_sandbox'){
  if(typeof value!=='string'||/[\x00-\x1f\\]/.test(value))return null;
  try{const u=new URL(value);if(mode==='mock')return provider==='momo'&&u.origin==='http://127.0.0.1:5001'&&!u.username&&!u.password&&/^\/pay\/[a-f0-9]{64}$/.test(u.pathname)&&!u.search&&!u.hash?value:null;const hosts=provider==='momo'?['test-payment.momo.vn']:provider==='zalopay'?['sbgateway.zalopay.vn','sandbox.zalopay.com.vn']:[];
    return u.protocol==='https:'&&hosts.includes(u.hostname)&&!u.username&&!u.password&&(!u.port||u.port==='443')?value:null;
  }catch{return null;}
}
export function gatewayView(data){
  if(!Array.isArray(data?.available)||data.available.some(p=>!providers.includes(p)))throw Error('Danh sách sandbox không hợp lệ.');
  const g=data.gateway;
  if(g===null)return {available:data.available,mode:data.mode,gateway:null};
  if(!g||!providers.includes(g.provider)||!['CREATING','OPEN','UNKNOWN','VERIFIED'].includes(g.state)||!Number.isSafeInteger(g.amount)||g.amount<=0)throw Error('Giao dịch sandbox không hợp lệ.');
  const url=g.pay_url?sandboxUrl(g.provider,g.pay_url,g.mode):null;
  if(g.pay_url&&!url)throw Error('URL không thuộc sandbox chính thức.');
  const qr=typeof g.qr_image==='string'&&g.qr_image.length<1000000&&/^data:image\/svg\+xml;base64,[A-Za-z0-9+/=]+$/.test(g.qr_image)?g.qr_image:null;
  return {available:data.available,mode:data.mode,gateway:{provider:g.provider,mode:g.mode,state:g.state,amount:g.amount,result_code:g.result_code??null,pay_url:url,qr_image:qr}};
}
export const readGateway=(id,options={})=>api('/api/payment/gateway/'+id,options).then(gatewayView);
export const startGateway=(id,provider,csrfToken,options={})=>{
  if(provider!=='momo')return Promise.reject(Error('Chọn nhà cung cấp hợp lệ.'));
  return api('/api/payment/gateway/'+id+'/start',{...options,method:'POST',body:{provider,...(options.method?{method:options.method}:{})},csrfToken,signal:options.signal??AbortSignal.timeout(45000)});
};
export const reconcileGateway=(id,csrfToken,options={})=>api('/api/payment/gateway/'+id+'/reconcile',{...options,method:'POST',body:{},csrfToken,signal:options.signal??AbortSignal.timeout(45000)});
