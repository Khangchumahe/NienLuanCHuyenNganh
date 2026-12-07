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
