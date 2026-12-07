import {useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {Link} from '../lib/router';
import {isProductId} from '../lib/catalogApi';
import {stockValue,variantBody} from '../lib/managementApi';
import {ManageShell,useRemote,useMutation,RemoteStatus,MutationStatus} from './ManageCommon';
function StockForm({variant,mutation}){
  const [value,setValue]=useState(String(variant.stock_quantity));
  return <form className="flex flex-wrap items-end gap-2" onSubmit={e=>{e.preventDefault();try{mutation.run('/api/admin/variants/'+variant.id+'/stock','PATCH',{stock_quantity:stockValue(value)});}catch(err){mutation.setError(err.message);}}}>
    <label className="text-sm">Tồn kho {variant.sku}<input type="number" min="0" step="1" required className="field mt-1 w-32" value={value} onChange={e=>setValue(e.target.value)} disabled={mutation.busy}/></label>
    <button className="btn-primary" disabled={mutation.busy||value===String(variant.stock_quantity)}>Lưu tồn kho</button></form>;
}
export default function ManageVariants({params}){
  const {user}=useAuth(),id=isProductId(params.id)?Number(params.id):null;
  const path=id?'/api/admin/products/'+id+'/variants':null;
  const r=useRemote(path),m=useMutation(r.reload);
  const [form,setForm]=useState({sku:'',color:'',size:'',stock_quantity:'0'});
  const rows=r.data?.variants;
  function submit(e){e.preventDefault();try{m.run(path,'POST',variantBody(form),()=>setForm({sku:'',color:'',size:'',stock_quantity:'0'}));}catch(err){m.setError(err.message);}}
  return <ManageShell title={'Biến thể sản phẩm #'+(id??'—')}><Link to="/manage/products" className="btn-outline mb-4">Về sản phẩm</Link>
    {!id&&<p role="alert">ID sản phẩm không hợp lệ.</p>}<RemoteStatus resource={r}/><MutationStatus mutation={m}/>
    {Array.isArray(rows)&&<><section className="card p-5 space-y-4"><h2 className="display text-2xl">SKU và tồn kho</h2>{rows.map(v=><article key={v.id} className="border-b pb-4"><p className="font-semibold">{v.sku} · {v.color} / {v.size}</p><p className="text-sm">Tồn hiện tại: {v.stock_quantity}</p><StockForm key={v.id+':'+r.revision} variant={v} mutation={m}/></article>)}{!rows.length&&<p>Chưa có biến thể.</p>}</section>
      {user.role==='ADMIN'&&<form className="card mt-5 p-5" onSubmit={submit}><h2 className="display text-2xl">Tạo biến thể</h2><div className="grid gap-3 sm:grid-cols-2 mt-4">{[['sku','SKU'],['color','Màu'],['size','Size'],['stock_quantity','Tồn ban đầu']].map(([k,label])=><label className="text-sm" key={k}>{label}<input required className="field mt-1" type={k==='stock_quantity'?'number':'text'} min={k==='stock_quantity'?0:undefined} step={k==='stock_quantity'?1:undefined} maxLength={k==='stock_quantity'?undefined:100} value={form[k]} disabled={m.busy} onChange={e=>setForm(old=>({...old,[k]:e.target.value}))}/></label>)}</div><button className="btn-primary mt-4" disabled={m.busy}>Thêm biến thể</button></form>}
      <p className="mt-4 text-xs">Backend hỗ trợ tạo biến thể và sửa tồn, chưa có API sửa SKU/màu/size hoặc xóa biến thể.</p></>}
  </ManageShell>;
}
