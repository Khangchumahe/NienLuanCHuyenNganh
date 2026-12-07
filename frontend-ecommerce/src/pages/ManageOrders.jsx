import {useState} from 'react';
import {Link} from '../lib/router';
import {formatVnd,isProductId} from '../lib/catalogApi';
import {ORDER_STATES,nextStates,ordersPath} from '../lib/managementApi';
import {ManageShell,useRemote,useMutation,RemoteStatus,MutationStatus,DataTable} from './ManageCommon';
export function ManageOrders(){
  const [status,setStatus]=useState(''),[page,setPage]=useState(1);
  const r=useRemote(ordersPath(status,page)),d=r.data;
  return <ManageShell title="Quản lý đơn hàng"><div className="flex flex-wrap items-end gap-3 mb-4"><label className="text-sm">Lọc trạng thái<select aria-label="Lọc trạng thái" className="field mt-1" value={status} onChange={e=>{setStatus(e.target.value);setPage(1);}}><option value="">Tất cả</option>{ORDER_STATES.map(s=><option key={s}>{s}</option>)}</select></label><button className="btn-outline" onClick={r.reload}>Tải lại</button></div><RemoteStatus resource={r}/>
    {Array.isArray(d?.orders)&&d.pagination&&<section className="card p-4"><p>{d.pagination.total} đơn hàng</p><DataTable label="Đơn hàng quản trị" rows={d.orders} columns={[{key:'order_code',label:'Mã đơn'},{key:'customer_name',label:'Khách hàng'},{key:'status',label:'Trạng thái'},{key:'total_amount',label:'Tổng tiền',render:o=>formatVnd(o.total_amount)},{key:'created_at',label:'Ngày tạo'},{key:'actions',label:'Thao tác',render:o=><Link className="btn-outline" to={'/manage/orders/'+o.id}>Chi tiết</Link>}]}/>
    <div className="flex gap-3 mt-4 items-center"><button className="btn-outline" disabled={page<=1} onClick={()=>setPage(n=>n-1)}>Trang trước</button><span>{page}/{Math.max(1,Math.ceil(d.pagination.total/d.pagination.page_size))}</span><button className="btn-outline" disabled={page*d.pagination.page_size>=d.pagination.total} onClick={()=>setPage(n=>n+1)}>Trang sau</button></div></section>}
  </ManageShell>;
}
export function ManageOrderDetail({params}){
  const id=isProductId(params.id)?Number(params.id):null;
  const path=id?'/api/admin/orders/'+id:null;
  const r=useRemote(path),m=useMutation(r.reload),d=r.data;
  const [desired,setDesired]=useState('');
  const allowed=nextStates(d?.order?.status).filter(s=>!d?.gateway||!['CANCELLED','REFUNDED'].includes(s));
  function submit(e){e.preventDefault();if(!allowed.includes(desired))return;if(!window.confirm('Xác nhận chuyển đơn sang '+desired+'? Backend kiểm tra giao dịch và hoàn kho nếu phù hợp.'))return;m.run(path+'/status','PATCH',{status:desired},()=>setDesired(''));}
  return <ManageShell title="Chi tiết đơn quản trị"><Link className="btn-outline mb-4" to="/manage/orders">Về danh sách</Link>{!id&&<p role="alert">ID đơn không hợp lệ.</p>}<RemoteStatus resource={r}/><MutationStatus mutation={m}/>
    {d?.order&&<section className="card p-5"><h2 className="display text-2xl">{d.order.order_code}</h2><p className="mt-2">Trạng thái: {d.order.status}</p><p>Tổng tiền: {formatVnd(d.order.total_amount)}</p><p className="mt-2 break-words">Người nhận: {d.order.customer_name} · {d.order.customer_phone} · {d.order.customer_address}</p>
      {allowed.length>0?<form className="flex flex-wrap items-end gap-3 mt-4" onSubmit={submit}><label className="text-sm">Trạng thái tiếp theo<select aria-label="Trạng thái tiếp theo" className="field mt-1" required value={allowed.includes(desired)?desired:''} disabled={m.busy} onChange={e=>setDesired(e.target.value)}><option value="">Chọn trạng thái</option>{allowed.map(s=><option key={s}>{s}</option>)}</select></label><button className="btn-primary" disabled={m.busy||!allowed.includes(desired)}>Cập nhật trạng thái</button></form>:<p className="mt-4 text-sm">Trạng thái cuối; không cho chuyển tiếp.</p>}
      <h3 className="font-semibold mt-6">Sản phẩm</h3><DataTable label="Chi tiết hàng" rows={d.items??[]} columns={[{key:'product_name',label:'Sản phẩm'},{key:'sku',label:'SKU'},{key:'color',label:'Màu'},{key:'size',label:'Size'},{key:'quantity',label:'SL'},{key:'subtotal',label:'Thành tiền',render:x=>formatVnd(x.subtotal)}]}/>
      {d.gateway&&<p className="mt-3 text-sm">Sandbox chính thức: {d.gateway.provider} · {d.gateway.state}. Hủy/hoàn tiền qua nhà cung cấp chưa được tích hợp.</p>}<h3 className="font-semibold mt-6">Giao dịch thanh toán thử nghiệm</h3><DataTable label="Giao dịch" rows={d.payments??[]} columns={[{key:'transaction_code',label:'Mã'},{key:'status',label:'Trạng thái'},{key:'amount',label:'Số tiền',render:x=>formatVnd(x.amount)}]}/>
      <h3 className="font-semibold mt-6">Lịch sử trạng thái</h3><DataTable label="Lịch sử trạng thái" rows={d.history??[]} columns={[{key:'old_status',label:'Trước'},{key:'new_status',label:'Sau'},{key:'changed_at',label:'Thời gian'},{key:'note',label:'Ghi chú'}]}/>
    </section>}
  </ManageShell>;
}
