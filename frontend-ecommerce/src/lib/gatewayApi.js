import {api} from './managementApi.js';
const sandboxHosts = {
  momo: ['test-payment.momo.vn'],
  zalopay: ['sbgateway.zalopay.vn', 'sandbox.zalopay.com.vn'],
  vnpay: ['sandbox.vnpayment.vn']
};
const providers = Object.keys(sandboxHosts);

export function sandboxUrl(provider, value) {
  if (typeof value !== 'string' || /[\x00-\x1f\\]/.test(value)) return null;
  try {
    const url = new URL(value);
    const hosts = Object.hasOwn(sandboxHosts, provider) ? sandboxHosts[provider] : [];
    if (url.protocol !== 'https:' || !hosts.includes(url.hostname) || url.username ||
        url.password || (url.port && url.port !== '443')) return null;
    if (provider === 'vnpay' && (url.pathname !== '/paymentv2/vpcpay.html' || url.hash)) return null;
    return value;
  } catch {
    return null;
  }
}
export function gatewayView(data){
  if(!Array.isArray(data?.available)||data.available.some(p=>!providers.includes(p)))throw Error('Danh sách sandbox không hợp lệ.');
  const base = {available: data.available, vnpay_local: data.vnpay_local === true, vnpay_setup_error:
    typeof data.vnpay_setup_error === 'string' ? data.vnpay_setup_error : null};
  const g=data.gateway;
  if(g===null)return {...base,gateway:null};
  if(!g||!providers.includes(g.provider)||!['CREATING','OPEN','UNKNOWN','VERIFIED','FAILED'].includes(g.state)||!Number.isSafeInteger(g.amount)||g.amount<=0)throw Error('Giao dịch sandbox không hợp lệ.');
  const url=g.pay_url?sandboxUrl(g.provider,g.pay_url):null;
  if(g.pay_url&&!url)throw Error('URL không thuộc sandbox chính thức.');
  const qr=typeof g.qr_image==='string'&&g.qr_image.length<1000000&&/^data:image\/svg\+xml;base64,[A-Za-z0-9+/=]+$/.test(g.qr_image)?g.qr_image:null;
  const retryRef = g.provider === 'vnpay' && g.state === 'FAILED' &&
    typeof g.retry_ref === 'string' && /^[a-f0-9]{24}$/.test(g.retry_ref) ? g.retry_ref : null;
  return {...base,gateway:{provider:g.provider,state:g.state,amount:g.amount,pay_url:url,qr_image:qr,retry_ref:retryRef}};
}
export const readGateway=(id,options={})=>api('/api/payment/gateway/'+id,options).then(gatewayView);
export const startGateway=(id,provider,csrfToken,options={})=>{
  if(!providers.includes(provider))return Promise.reject(Error('Chọn nhà cung cấp hợp lệ.'));
  const {retryRef, ...requestOptions} = options;
  const body = retryRef ? {provider, retry_ref: retryRef} : {provider};
  return api('/api/payment/gateway/'+id+'/start',{...requestOptions,method:'POST',body,csrfToken,signal:options.signal??AbortSignal.timeout(45000)});
};
export const reconcileGateway=(id,csrfToken,options={})=>api('/api/payment/gateway/'+id+'/reconcile',{...options,method:'POST',body:{},csrfToken,signal:options.signal??AbortSignal.timeout(45000)});
