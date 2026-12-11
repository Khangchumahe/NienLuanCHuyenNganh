import { sanitizeCart, quoteCart, CART_KEY } from './cart.js';
export const ATTEMPT_KEY='aura-fashion:checkout-attempt-ui5';
export class CheckoutError extends Error {
  constructor(message, {status=0, uncertain=false}={}) {super(message);this.name='CheckoutError';this.status=status;this.uncertain=uncertain;}
}
const positive=n=>Number.isSafeInteger(n)&&n>0;
const amount=n=>Number.isSafeInteger(n)&&n>=0;
const isCode=(value,prefix)=>typeof value==='string'&&new RegExp('^'+prefix+'-[A-F0-9]{10}$').test(value);
export function checkoutBody({name,phone,address},cart) {
  const customer={name:String(name??'').trim(),phone:String(phone??'').trim(),address:String(address??'').trim()};
  if(customer.name.length<2||customer.name.length>120) throw new CheckoutError('Họ tên phải từ 2 đến 120 ký tự.');
  if(!/^(?:\+?84|0)(?:3|5|7|8|9)\d{8}$/.test(customer.phone)) throw new CheckoutError('Số điện thoại Việt Nam không hợp lệ.');
  if(customer.address.length<5||customer.address.length>300) throw new CheckoutError('Địa chỉ phải từ 5 đến 300 ký tự.');
  if(!Array.isArray(cart)||!cart.length||sanitizeCart(cart).length!==cart.length) throw new CheckoutError('Giỏ hàng không hợp lệ.');
  return {customer,items:cart.map(({variant_id,quantity})=>({variant_id,quantity})),payment_method:'VIRTUAL_SANDBOX'};
}
export function verifyQuote(cart,previous,freshProducts) {
  const fresh=quoteCart(cart,freshProducts);
  if(!fresh.valid||!previous?.valid||fresh.items.length!==previous.items.length||
    fresh.items.some((item,i)=>item.variant_id!==previous.items[i].variant_id||item.quantity!==previous.items[i].quantity||item.price!==previous.items[i].price)) {
    throw new CheckoutError('Giá hoặc tồn kho đã thay đổi. Hãy xem lại giỏ trước khi đặt hàng.');
  }
  return fresh;
}
async function request(path,{body,csrfToken,fetcher=fetch,signal,idempotencyKey}={}) {
  if(body!==undefined&&(typeof csrfToken!=='string'||!csrfToken.trim()))throw new CheckoutError('Thiếu CSRF token. Kiểm tra lại phiên đăng nhập.');
  const headers={Accept:'application/json',...(body!==undefined?{'Content-Type':'application/json','X-CSRF-Token':csrfToken}:{})};
  if(idempotencyKey && body !== undefined) headers['Idempotency-Key']=idempotencyKey;
  let res,payload;
  try{
    res=await fetcher(path,{method:body===undefined?'GET':'POST',credentials:'same-origin',cache:'no-store',headers,signal:signal??AbortSignal.timeout(20000),...(body===undefined?{}:{body:JSON.stringify(body)})});
    payload=await res.json();
  }catch{throw new CheckoutError('Không nhận được phản hồi JSON từ Flask.',{uncertain:body!==undefined});}
  if(!res.ok||payload?.success!==true) {
    const rejected=payload?.success===false&&[400,401,403,409,429].includes(res.status);
    throw new CheckoutError(typeof payload?.error==='string'?payload.error:typeof payload?.message==='string'?payload.message:'Yêu cầu không thành công.',{status:res.status,uncertain:body!==undefined&&!rejected});
  }
  return payload.data??payload;
}
export async function createCheckout(body,csrfToken,options={}) {
  const data=await request('/api/customer/checkout',{...options,body,csrfToken});
  if(!positive(data?.order_id)||!isCode(data.order_code,'ORD')||!isCode(data.transaction_code,'TRX')||!amount(data.total_amount)||data.status!=='PENDING_PAYMENT'){
    throw new CheckoutError('Phản hồi tạo đơn thiếu thông tin xác nhận.',{uncertain:true});
  }
  // The simulator's checksum and gateway-shaped payload are deliberately not persisted.
  return {orderId:data.order_id,orderCode:data.order_code,transactionCode:data.transaction_code,total:data.total_amount,status:data.status,...(data.coupon_code?{couponCode:data.coupon_code,discount:data.discount}:{})};
}
// The server scopes this list to the current CUSTOMER; no client-supplied user ID.
export async function readCustomerOrders(options={}) {
  const data=await request('/api/customer/orders',options);
  if(!Array.isArray(data?.orders))throw new CheckoutError('Phản hồi danh sách đơn không hợp lệ.');
  const seen=new Set();
  return data.orders.map(o=>{
    if(!o||!positive(o.id)||seen.has(o.id)||!isCode(o.order_code,'ORD')||!amount(o.total_amount)||typeof o.status!=='string'||!o.status.trim()||typeof o.created_at!=='string'||!o.created_at.trim())throw new CheckoutError('Dữ liệu đơn hàng không hợp lệ.');
    seen.add(o.id);
    return {id:o.id,order_code:o.order_code,total_amount:o.total_amount,status:o.status,created_at:o.created_at};
  });
}
export async function readOrder(id,options={}) {
  if(!positive(id)) throw new CheckoutError('ID đơn hàng không hợp lệ.');
  const data=await request('/api/customer/orders/'+id,options);
  const o=data?.order;
  if(!o||o.id!==id||!isCode(o.order_code,'ORD')||typeof o.status!=='string'||!amount(o.total_amount)||!Array.isArray(data.items)||!Array.isArray(data.history))throw new CheckoutError('Phản hồi chi tiết đơn không hợp lệ.');
  return {order:o,items:data.items,history:data.history,...(Object.prototype.hasOwnProperty.call(data,'payment')?{payment:data.payment}:{}),...(data.gateway?{gateway:data.gateway}:{})};
}
// Persistent browser marker is NOT server-side idempotency. It survives reload,
// contains no identity or payment details, and never causes an automatic retry.
export function hasAttempt(storage) {
  try{return storage.getItem(ATTEMPT_KEY)!==null;}catch{return true;}
}
let inFlight=false;
export const attemptInFlight=()=>inFlight;
export function beginAttempt(storage) {
  if(inFlight||hasAttempt(storage))throw new CheckoutError('Cần đối chiếu lần đặt hàng trước.');
  try{storage.setItem(ATTEMPT_KEY,'pending');}
  catch{throw new CheckoutError('Không thể lưu trạng thái chống gửi lại. Không gửi yêu cầu đặt hàng.');}
  inFlight=true;
}
export function finishAttempt(storage,{uncertain=false}={}) {
  inFlight=false;
  if(!uncertain)try{storage.removeItem(ATTEMPT_KEY);}catch{/* retain marker if removal fails */}
}
export function acknowledgeAttempt(storage) {
  if(inFlight)throw new CheckoutError('Yêu cầu vẫn đang xử lý. Không gửi lại.');
  storage.removeItem(ATTEMPT_KEY);
}
export function consumePurchasedCart(current,submitted) {
  const purchased=new Map(submitted.map(l=>[l.variant_id,l]));
  return current.flatMap(l=>{
    const old=purchased.get(l.variant_id);
    if(!old||old.product_id!==l.product_id)return [l];
    const quantity=l.quantity-old.quantity;
    return quantity>0?[{...l,quantity}]:[];
  });
}
