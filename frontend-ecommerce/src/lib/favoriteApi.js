import {imageUrl} from './catalogApi.js';
export class FavoriteError extends Error {
  constructor(message,status=0){super(message);this.name='FavoriteError';this.status=status;}
}
const positive=n=>Number.isSafeInteger(n)&&n>0;
const price=n=>typeof n==='number'&&Number.isFinite(n)&&n>=0;
async function request(path,{method='GET',csrfToken,fetcher=fetch,signal}={}){
  if(method!=='GET'&&(typeof csrfToken!=='string'||!csrfToken.trim()))throw new FavoriteError('Thiếu CSRF token. Kiểm tra lại phiên.');
  let res,p;
  try{
    res=await fetcher(path,{method,credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json',...(method==='GET'?{}:{'X-CSRF-Token':csrfToken})},signal:signal??AbortSignal.timeout(15000)});
    p=await res.json();
  }catch{throw new FavoriteError('Không nhận được phản hồi yêu thích từ Flask. Cập nhật lại danh sách.');}
  if(!res.ok||p?.success!==true)throw new FavoriteError(typeof p?.error==='string'?p.error:'Không thực hiện được yêu cầu yêu thích.',res.status);
  return p.data??p;
}
export async function readFavorites(options={}){
  const data=await request('/api/customer/favorites',{...options,method:'GET'});
  if(!Array.isArray(data?.products))throw new FavoriteError('Danh sách yêu thích không hợp lệ.');
  const seen=new Set();
  return data.products.map(p=>{
    if(!p||!positive(p.id)||seen.has(p.id)||typeof p.name!=='string'||!p.name.trim()||!price(p.price)||(p.discount_price!=null&&!price(p.discount_price)))throw new FavoriteError('Dữ liệu sản phẩm yêu thích không hợp lệ.');
    seen.add(p.id);
    return {id:p.id,name:p.name,price:p.discount_price??p.price,image:imageUrl(p.image_url)};
  });
}
export async function setFavorite(productId,wanted,csrfToken,options={}){
  if(!positive(productId)||typeof wanted!=='boolean')throw new FavoriteError('Yêu cầu yêu thích không hợp lệ.');
  const p=await request('/api/customer/favorites/'+productId,{...options,method:wanted?'PUT':'DELETE',csrfToken});
  if(p?.is_favorite!==wanted)throw new FavoriteError('Chưa xác nhận được thay đổi yêu thích. Cập nhật lại danh sách.');
  return p.is_favorite;
}
