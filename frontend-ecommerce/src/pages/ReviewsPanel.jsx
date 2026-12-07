import {useEffect,useRef,useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {Link} from '../lib/router';
import {readReviews,saveReview,deleteReview} from '../lib/managementApi';

export default function ReviewsPanel({productId}){
  const {user,status,csrfToken,busy:authBusy}=useAuth();
  const [page,setPage]=useState(1),[revision,setRevision]=useState(0),[state,setState]=useState(null);
  const [rating,setRating]=useState(5),[comment,setComment]=useState(''),[busy,setBusy]=useState(false),[notice,setNotice]=useState('');
  const lock=useRef(false);
  const owner=status==='authenticated'?user.id:null;
  useEffect(()=>{
    if(status==='loading'||status==='error')return;
    let active=true;const controller=new AbortController();
    readReviews(productId,page,{signal:controller.signal}).then(data=>{if(active){setState({owner,page,revision,data});setRating(data.own_review?.rating??5);setComment(data.own_review?.comment??'');}}).catch(e=>{if(active)setState({owner,page,revision,error:e.message});});
    return()=>{active=false;controller.abort();};
  },[productId,owner,status,page,revision]);
  const current=state?.owner===owner&&state?.page===page&&state?.revision===revision?state:null;
  const data=current?.data;
  async function mutate(remove){
    if(lock.current||authBusy||!data?.can_review||user?.role!=='CUSTOMER'||!csrfToken)return;
    if(remove&&!window.confirm('Xóa đánh giá của bạn?'))return;
    lock.current=true;setBusy(true);setNotice('');
    try{if(remove)await deleteReview(productId,csrfToken);else await saveReview(productId,rating,comment,csrfToken);setNotice('Backend đã xác nhận thay đổi.');}
    catch(e){setNotice(e.message);}
    finally{lock.current=false;setBusy(false);setPage(1);setRevision(n=>n+1);}
  }
  return <section className="card mt-8 p-6" aria-label="Đánh giá sản phẩm">
    <h2 className="display text-2xl">Đánh giá sản phẩm</h2>
    <p className="mt-2 text-sm">Đánh giá từ tài khoản khách hàng. Backend hiện không yêu cầu đã mua hàng.</p>
    {notice&&<p role="status" className="mt-3">{notice}</p>}
    {!current?<p role="status" className="mt-4">Đang tải đánh giá…</p>:current.error?<p role="alert" className="mt-4 text-red-800">{current.error}</p>:<>
      <p className="mt-4 font-semibold">{data.summary.average_rating}/5 · {data.summary.review_count} đánh giá</p>
      {data.reviews.length===0?<p className="mt-3">Chưa có đánh giá.</p>:<div className="mt-4 divide-y">{data.reviews.map(r=><article key={r.id} className="py-3"><p className="font-semibold">{r.reviewer_name} · {r.rating}/5 {r.is_owner?' · Của bạn':''}</p><p className="whitespace-pre-wrap break-words">{r.comment}</p><p className="text-xs text-stone-600">{r.updated_at}</p></article>)}</div>}
      <div className="mt-4 flex gap-3 items-center"><button className="btn-outline" disabled={busy||page<=1} onClick={()=>setPage(n=>n-1)}>Trang trước</button><span>{page}/{data.pages}</span><button className="btn-outline" disabled={busy||page>=data.pages} onClick={()=>setPage(n=>n+1)}>Trang sau</button></div>
      {data.can_review&&user?.role==='CUSTOMER'?<form className="mt-6 space-y-3" onSubmit={e=>{e.preventDefault();mutate(false);}}>
        <h3 className="font-semibold">{data.own_review?'Sửa đánh giá của bạn':'Viết đánh giá'}</h3>
        <label className="block text-sm">Số sao<select aria-label="Số sao" className="field mt-1" value={rating} disabled={busy} onChange={e=>setRating(Number(e.target.value))}>{[1,2,3,4,5].map(n=><option key={n} value={n}>{n}</option>)}</select></label>
        <label className="block text-sm">Nhận xét<textarea aria-label="Nhận xét" className="field mt-1" required maxLength={2000} value={comment} disabled={busy} onChange={e=>setComment(e.target.value)}/></label>
        <button className="btn-primary" disabled={busy||authBusy||!comment.trim()||!csrfToken}>Lưu đánh giá</button>
        {data.own_review&&<button type="button" className="btn-outline ml-3" disabled={busy||authBusy} onClick={()=>mutate(true)}>Xóa đánh giá</button>}
      </form>:!user?<Link className="btn-outline mt-4 inline-flex" to={'/login?next='+encodeURIComponent('/product/'+productId)}>Đăng nhập để đánh giá</Link>:null}
    </>}
    <button className="btn-outline mt-4" disabled={busy} onClick={()=>{setNotice('');setRevision(n=>n+1);}}>Tải lại đánh giá</button>
  </section>;
}
