// Local payment simulator only. Manual entry is restricted to known test-card / wallet identities.
import { CheckoutError } from './checkoutApi.js';
const isCode=v=>typeof v==='string'&&/^TRX-[A-F0-9]{10}$/.test(v);
const positive=n=>Number.isSafeInteger(n)&&n>0;
const str=v=>typeof v==='string'&&v.length>0;
export function pendingPayment(data) {
  const p=data?.payment,o=data?.order;
  if(o?.status!=='PENDING_PAYMENT'||!positive(o.id)||!p||p.status!=='PENDING'||!isCode(p.transaction_code)||!Number.isSafeInteger(p.amount)||p.amount<0||p.amount!==o.total_amount)return null;
  return {orderId:o.id,transactionCode:p.transaction_code,amount:p.amount};
}
export function pendingPaymentIssue(data){
  if(pendingPayment(data))return '';
  if(data?.order?.status==='PENDING_PAYMENT'&&!Object.prototype.hasOwnProperty.call(data,'payment'))return 'API chi tiết đơn chưa trả trường payment. Hãy chạy Flask từ D:\\NienLuan_frontend (cùng phiên bản React), không phải backend thực nghiệm, rồi bấm Đọc lại.';
  return 'Đơn chưa có giao dịch PENDING hợp lệ hoặc số tiền không khớp. Đọc lại đơn; nếu vẫn lỗi, kiểm tra dữ liệu giao dịch ở backend. Không tạo hoặc đoán mã giao dịch.';
}
export function normalizeSamples(data){
  if(!Array.isArray(data?.cards)||!Array.isArray(data?.wallets))throw new CheckoutError('Danh sách phương thức mẫu không hợp lệ.');
  const cards=data.cards.filter(c=>c&&str(c.id)&&['CREDIT','ATM'].includes(c.category)&&str(c.brand)&&str(c.card_number)&&str(c.expiry_date)&&typeof c.cvv==='string'&&str(c.otp)).map(c=>({id:c.id,type:c.category,label:c.brand+' · '+(c.issuer||'Thẻ mẫu'),description:typeof c.description==='string'?c.description:'',behavior:c.behavior,number:c.card_number,holder:typeof c.card_holder==='string'?c.card_holder:'',expiry:c.expiry_date,cvv:c.cvv,otp:c.otp}));
  const wallets=data.wallets.filter(w=>w&&str(w.id)&&str(w.name)&&str(w.phone)&&str(w.otp)).map(w=>({id:w.id,type:'WALLET',label:w.name,description:'Ví mẫu mô phỏng',behavior:w.behavior,phone:w.phone,otp:w.otp}));
  const samples=[...cards,...wallets];
  if(!samples.length||new Set(samples.map(s=>s.id)).size!==samples.length)throw new CheckoutError('Không có phương thức mẫu hợp lệ.');
  return samples;
}
async function request(path,{body,csrfToken,fetcher=fetch,signal}={}){
  if(body!==undefined&&!str(csrfToken))throw new CheckoutError('Thiếu CSRF token.');
  let res,p;
  try{
    res=await fetcher(path,{method:body===undefined?'GET':'POST',credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json',...(body===undefined?{}:{'Content-Type':'application/json','X-CSRF-Token':csrfToken})},signal:signal??AbortSignal.timeout(20000),...(body===undefined?{}:{body:JSON.stringify(body)})});
    p=await res.json();
  }catch{throw new CheckoutError('Không nhận được phản hồi từ Flask. Đọc lại đơn trước khi thử lại.',{uncertain:body!==undefined});}
  if(!res.ok||p?.success!==true){
    const err=new CheckoutError(typeof p?.error==='string'?p.error:typeof p?.message==='string'?p.message:'Yêu cầu thất bại.',{status:res.status,uncertain:body!==undefined&&(res.status>=500||p?.success!==false)});
    err.code=p?.error_code;throw err;
  }
  return p.data??p;
}
export async function readSamples(options={}){return normalizeSamples(await request('/api/payment/test-cards',options));}
export function paymentBody(data,samples,selectedId,otp){
  const p=pendingPayment(data);
  if(!p)throw new CheckoutError('Không xác nhận được giao dịch đang chờ thanh toán.');
  const sample=samples.find(s=>s.id===selectedId);
  if(!sample||!['CREDIT','ATM','WALLET'].includes(sample.type))throw new CheckoutError('Chọn phương thức mẫu do backend cung cấp.');
  if(typeof otp!=='string'||!/^\d{6}$/.test(otp))throw new CheckoutError('OTP mẫu phải gồm 6 chữ số.');
  return {transaction_code:p.transactionCode,payment_type:sample.type,otp,...(sample.type==='WALLET'?{wallet_data:{phone:sample.phone}}:{card_data:{card_number:sample.number,expiry_date:sample.expiry,cvv:sample.cvv}})};
}
// Manual form: do not send unknown card numbers or phone numbers to Flask.
const digits=v=>typeof v==='string'?v.replace(/[\s-]/g,''):'';
export function enteredPaymentBody(data,samples,selectedId,fields){
  const base=paymentBody(data,samples,selectedId,fields?.otp);
  const sample=samples.find(s=>s.id===selectedId);
  if(sample.type==='WALLET'){
    const phone=typeof fields.phone==='string'?fields.phone.trim():'';
    if(phone!==sample.phone)throw new CheckoutError('Chỉ nhập số điện thoại ví mẫu đang chọn. Không gửi số điện thoại thật.');
    return {...base,wallet_data:{phone}};
  }
  const number=digits(fields.number);
  if(!/^\d{12,19}$/.test(number)||number!==digits(sample.number))throw new CheckoutError('Số thẻ phải khớp thẻ thử nghiệm đang chọn. Không gửi thông tin thẻ thật.');
  const expiry=typeof fields.expiry==='string'?fields.expiry.trim():'';
  if(!/^(0[1-9]|1[0-2])\/(\d{2}|\d{4})$/.test(expiry))throw new CheckoutError('Nhập ngày hết hạn theo MM/YY hoặc MM/YYYY.');
  const cvv=sample.type==='CREDIT'?fields.cvv:'';
  if(sample.type==='CREDIT'&&(typeof cvv!=='string'||!/^\d{3,4}$/.test(cvv)))throw new CheckoutError('CVV thử nghiệm phải gồm 3–4 chữ số.');
  return {...base,card_data:{card_number:number,expiry_date:expiry,cvv}};
}
export async function payEntered(data,samples,selectedId,fields,csrfToken,options={}){
  const body=enteredPaymentBody(data,samples,selectedId,fields);
  const p=await request('/api/payment/process-card',{...options,body,csrfToken});
  if(p?.order_id!==data.order.id||p.transaction_code!==body.transaction_code)throw new CheckoutError('Không xác nhận được phản hồi thanh toán. Đọc lại đơn.',{uncertain:true});
  return p;
}
export async function paySample(data,samples,selectedId,otp,csrfToken,options={}){
  const body=paymentBody(data,samples,selectedId,otp);
  const p=await request('/api/payment/process-card',{...options,body,csrfToken});
  if(p?.order_id!==data.order.id||p.transaction_code!==body.transaction_code)throw new CheckoutError('Không xác nhận được phản hồi thanh toán. Đọc lại đơn.',{uncertain:true});
  return p;
}
export async function cancelPending(data,csrfToken,options={}){
  if(!data?.order||data.order.status!=='PENDING_PAYMENT'||!positive(data.order.id))throw new CheckoutError('Chỉ có thể hủy đơn đang chờ thanh toán.');
  const result=await request('/api/customer/orders/'+data.order.id+'/cancel',{...options,body:{},csrfToken});
  if(result?.order_id!==data.order.id||result.new_status!=='CANCELLED')throw new CheckoutError('Không xác nhận được phản hồi hủy. Đọc lại đơn.',{uncertain:true});
  return result;
}
