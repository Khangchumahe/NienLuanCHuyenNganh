import {useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {Link} from '../lib/router';
import {formatVnd} from '../lib/catalogApi';
import {productBody} from '../lib/managementApi';
import {ManageShell,useRemote,useMutation,RemoteStatus,MutationStatus,DataTable} from './ManageCommon';
const fields=[['name','Tên sản phẩm'],['slug','Slug'],['price','Giá gốc'],['discount_price','Giá giảm'],['material','Chất liệu'],['style','Phong cách'],['size_guide','Bảng size'],['description','Mô tả'],['image_url','Đường dẫn ảnh']];
function ProductForm({product,categories,mutation,onClose}){
  const [form,setForm]=useState(()=>Object.fromEntries([...fields.map(([k])=>[k,String(product?.[k]??'')]),['category_id',String(product?.category_id??'')]]));
  const update=(k,v)=>setForm(old=>({...old,[k]:v}));
  function submit(e){e.preventDefault();try{const body=productBody(form);mutation.run('/api/admin/products'+(product?'/'+product.id:''),product?'PUT':'POST',body,onClose);}catch(e){mutation.setError(e.message);}}
  return <form className="card p-5 mt-5" onSubmit={submit} aria-label="Biểu mẫu sản phẩm"><h2 className="display text-2xl">{product?'Sửa sản phẩm':'Thêm sản phẩm'}</h2><p className="mt-2 text-xs">Backend xác nhận dữ liệu; sản phẩm mới mặc định công bố, cần tạo SKU trước khi bán.</p>
    <div className="mt-4 grid gap-3 sm:grid-cols-2">{fields.map(([k,label])=><label key={k} className="block text-sm">{label}{['size_guide','description'].includes(k)?<textarea className="field mt-1" value={form[k]} onChange={e=>update(k,e.target.value)} disabled={mutation.busy}/>:<input className="field mt-1" required={['name','slug','price'].includes(k)} type={['price','discount_price'].includes(k)?'number':'text'} min={['price','discount_price'].includes(k)?0:undefined} step={['price','discount_price'].includes(k)?'any':undefined} value={form[k]} onChange={e=>update(k,e.target.value)} disabled={mutation.busy}/>}</label>)}
      <label className="block text-sm">Danh mục<select aria-label="Danh mục" className="field mt-1" value={form.category_id} required onChange={e=>update('category_id',e.target.value)} disabled={mutation.busy}><option value="">Chọn danh mục</option>{categories.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label></div>
    <button className="btn-primary mt-4" disabled={mutation.busy}>Lưu sản phẩm</button><button type="button" className="btn-outline ml-3" disabled={mutation.busy} onClick={onClose}>Đóng biểu mẫu</button>
  </form>;
}
export default function ManageProducts(){
  const {user}=useAuth(),admin=user.role==='ADMIN';
  const r=useRemote('/api/admin/products'),cats=useRemote(admin?'/api/categories':null);
  const m=useMutation(r.reload);
  const [search,setSearch]=useState(''),[editing,setEditing]=useState(null);
  const all=r.data?.products, categories=cats.data?.categories;
  const rows=Array.isArray(all)?all.filter(p=>(p.name+' '+p.slug+' '+p.id).toLowerCase().includes(search.toLowerCase())):[];
  function visibility(p){if(window.confirm('Đổi trạng thái công bố sản phẩm?'))m.run('/api/admin/products/'+p.id+'/visibility','PATCH',{is_published:!p.is_published});}
  function remove(p){if(window.confirm('Xóa sản phẩm? Nếu có tham chiếu, backend có thể ẩn để bảo toàn lịch sử.'))m.run('/api/admin/products/'+p.id,'DELETE');}
  return <ManageShell title="Quản lý sản phẩm">
    <p className="text-sm mb-4">{admin?'Admin có thể tạo, sửa, ẩn/công bố và xóa/lưu trữ.':'Staff chỉ xem sản phẩm và cập nhật tồn kho tại trang biến thể.'} Danh mục lấy từ API, không có CRUD danh mục.</p>
    <div className="flex flex-wrap gap-3"><input aria-label="Tìm sản phẩm quản trị" className="field max-w-sm" value={search} onChange={e=>setSearch(e.target.value)}/><button className="btn-outline" onClick={r.reload} disabled={m.busy}>Tải lại</button>{admin&&Array.isArray(categories)&&<button className="btn-primary" disabled={m.busy} onClick={()=>setEditing({})}>Thêm sản phẩm</button>}</div>
    <RemoteStatus resource={r}/>{admin&&<RemoteStatus resource={cats}/>}<MutationStatus mutation={m}/>
    {admin&&editing&&Array.isArray(categories)&&<ProductForm key={editing.id??'new'} product={editing.id?editing:null} categories={categories} mutation={m} onClose={()=>setEditing(null)}/>}
    {r.data&&!Array.isArray(all)&&<p role="alert">Phản hồi sản phẩm không hợp lệ.</p>}
    {Array.isArray(all)&&<section className="card mt-5 p-4"><p>{rows.length} sản phẩm</p><DataTable label="Sản phẩm quản trị" rows={rows} columns={[
      {key:'id',label:'ID'},{key:'name',label:'Tên'},{key:'category_name',label:'Danh mục'},{key:'price',label:'Giá bán',render:p=>formatVnd(p.discount_price??p.price)},{key:'total_stock',label:'Tồn'},{key:'is_published',label:'Công bố',render:p=>p.is_published?'Đang bán':'Đã ẩn'},
      {key:'actions',label:'Thao tác',render:p=><div className="flex flex-wrap gap-2"><Link className="btn-outline" to={'/manage/products/'+p.id+'/variants'}>Biến thể</Link>{admin&&<><button className="btn-outline" disabled={m.busy} onClick={()=>setEditing(p)}>Sửa</button><button className="btn-outline" disabled={m.busy} onClick={()=>visibility(p)}>{p.is_published?'Ẩn':'Công bố'}</button><button className="btn-outline" disabled={m.busy} onClick={()=>remove(p)}>Xóa / lưu trữ</button></>}</div>}
    ]}/></section>}
  </ManageShell>;
}
