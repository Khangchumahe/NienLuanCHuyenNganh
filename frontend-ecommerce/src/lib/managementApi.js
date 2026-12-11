// Shared transport for the remaining social and management endpoints.
export class ApiError extends Error {
  constructor(message,status=0){super(message);this.status=status;this.name='ApiError';}
}
export const validId=n=>Number.isSafeInteger(n)&&n>0;
export async function api(path,{method='GET',body,csrfToken,signal,fetcher=fetch}={}){
  if(method!=='GET'&&(typeof csrfToken!=='string'||!csrfToken.trim()))throw new ApiError('Thiếu CSRF token.');
  let response,payload;
  try{
    response=await fetcher(path,{method,credentials:'same-origin',cache:'no-store',signal:signal??AbortSignal.timeout(20000),headers:{Accept:'application/json',...(method==='GET'?{}:{'X-CSRF-Token':csrfToken}),...(body===undefined?{}:{'Content-Type':'application/json'})},...(body===undefined?{}:{body:JSON.stringify(body)})});
    payload=await response.json();
  }catch{throw new ApiError('Không nhận được phản hồi JSON từ Flask. Đọc lại dữ liệu trước khi thử lại.');}
  if(!response.ok||payload?.success!==true)throw new ApiError(typeof payload?.error==='string'?payload.error:'Yêu cầu không thành công.',response.status);
  return payload.data??payload;
}
export function reviewBody(rating,comment){
  if(!Number.isInteger(rating)||rating<1||rating>5||typeof comment!=='string'||Array.from(comment.trim()).length<1||Array.from(comment.trim()).length>2000)throw new ApiError('Chọn 1–5 sao và nhận xét 1–2000 ký tự.');
  return {rating,comment:comment.trim()};
}
export async function readReviews(id,page=1,options={}){
  if(!validId(id)||!validId(page)||page>100000)throw new ApiError('Sản phẩm hoặc trang không hợp lệ.');
  const data=await api('/api/products/'+id+'/reviews?page='+page,options);
  if(!data?.summary||!Number.isInteger(data.summary.review_count)||data.summary.review_count<0||typeof data.summary.average_rating!=='number'||data.summary.average_rating<0||data.summary.average_rating>5||!Array.isArray(data.reviews)||!validId(data.pages)||data.page!==page||typeof data.can_review!=='boolean')throw new ApiError('Phản hồi đánh giá không hợp lệ.');
  return data;
}
export async function saveReview(id,rating,comment,csrfToken,options={}){
  if(!validId(id))throw new ApiError('ID sản phẩm không hợp lệ.');
  return api('/api/products/'+id+'/review',{...options,method:'PUT',body:reviewBody(rating,comment),csrfToken});
}
export async function deleteReview(id,csrfToken,options={}){
  if(!validId(id))throw new ApiError('ID sản phẩm không hợp lệ.');
  return api('/api/products/'+id+'/review',{...options,method:'DELETE',csrfToken});
}

export const MANAGEMENT_ROLES=['ADMIN','STAFF'];
export const ORDER_STATES=['PENDING_PAYMENT','PAID','SHIPPING','DELIVERED','CANCELLED','REFUNDED'];
export const nextStates=status=>status==='PENDING_PAYMENT'?['CANCELLED']:status==='PAID'?['SHIPPING','CANCELLED','REFUNDED']:status==='SHIPPING'?['DELIVERED']:[];
export function managementNav(role){
  return [...(role==='ADMIN'?[{to:'/admin/dashboard',label:'Dashboard quản trị'},{to:'/admin/system',label:'Thống kê SQL & RAG'},{to:'/manage/coupons',label:'Coupon'}]:[]),...(MANAGEMENT_ROLES.includes(role)?[{to:'/manage/products',label:'Quản lý sản phẩm và tồn kho'},{to:'/manage/orders',label:'Quản lý đơn hàng'},{to:'/manage/stock-receipts',label:'Phiếu nhập kho'}]:[])];
}
export function stockValue(value){
  if(typeof value==='string'&&!/^\d+$/.test(value.trim()))throw new ApiError('Tồn kho phải là số nguyên không âm.');
  if(typeof value!=='number'&&typeof value!=='string')throw new ApiError('Tồn kho không hợp lệ.');
  const n=Number(value);
  if(!Number.isSafeInteger(n)||n<0)throw new ApiError('Tồn kho phải là số nguyên không âm.');
  return n;
}
function money(value){
  if((typeof value!=='number'&&typeof value!=='string')||String(value).trim()===''||!Number.isFinite(Number(value))||Number(value)<0||Number(value)>1e12)throw new ApiError('Giá phải từ 0 đến 1 nghìn tỷ.');
  return Number(value);
}
export function productBody(values){
  const name=String(values.name??'').trim(),slug=String(values.slug??'').trim(),category_id=Number(values.category_id);
  if(!name||!slug||!validId(category_id))throw new ApiError('Tên, slug và danh mục bắt buộc.');
  const price=money(values.price);
  const discount_price=values.discount_price==null||String(values.discount_price).trim()===''?null:money(values.discount_price);
  if(discount_price!==null&&discount_price>price)throw new ApiError('Giá giảm không được lớn hơn giá gốc.');
  const body={name,slug,category_id,price,discount_price};
  for(const k of ['description','material','style','size_guide','image_url'])body[k]=String(values[k]??'').trim();
  return body;
}
export function variantBody(values){
  const body={};
  for(const k of ['sku','color','size']){
    const v=typeof values[k]==='string'?values[k].trim():'';
    if(!v||Array.from(v).length>100)throw new ApiError('SKU, màu và size bắt buộc, tối đa 100 ký tự.');
    body[k]=v;
  }
  body.stock_quantity=stockValue(values.stock_quantity);
  return body;
}
export function ordersPath(status,page){
  if(status&&!ORDER_STATES.includes(status)||!validId(page))throw new ApiError('Bộ lọc đơn không hợp lệ.');
  const q=new URLSearchParams({page:String(page),page_size:'20'});
  if(status)q.set('status',status);
  return '/api/admin/orders?'+q;
}
