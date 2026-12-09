import '../../../static/js/sales-report.js';
import {formatVnd} from '../lib/catalogApi';
import {ManageShell,useRemote,RemoteStatus,DataTable} from './ManageCommon';
export default function AdminDashboard(){
  const r=useRemote('/api/admin/dashboard/summary'),d=r.data;
  const stats=d?.stats,days=d?.charts?.daily_revenue,states=d?.charts?.order_statuses;
  const metrics=[['products','Sản phẩm'],['active_products','Đang công bố'],['orders','Đơn hàng'],['pending','Chờ thanh toán'],['revenue','Doanh thu'],['low_stock_variants','SKU tồn ≤ 5']];
  const max=Math.max(1,...(days??[]).map(x=>x.revenue));
  return <ManageShell title="Dashboard quản trị"><button className="btn-outline mb-4" onClick={r.reload}>Cập nhật thống kê</button><RemoteStatus resource={r}/>
    <section className="card mb-5 p-6"><aura-sales></aura-sales></section>
    {d&&(!stats||!Array.isArray(days)||!Array.isArray(states)?<p role="alert">Dữ liệu dashboard không hợp lệ.</p>:<>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{metrics.map(([k,label])=><section key={k} className="card p-5"><h2 className="text-sm text-stone-600">{label}</h2><p className="mt-2 text-2xl font-semibold" data-stat={k}>{k==='revenue'?formatVnd(stats[k]):String(stats[k]??'—')}</p></section>)}</div>
      <section className="card mt-5 p-6"><h2 className="display text-2xl">Doanh thu 7 ngày</h2><p className="mt-2 text-xs">Theo ngày tạo đơn, giờ Việt Nam; chỉ PAID, SHIPPING, DELIVERED. Không phải doanh thu tiền thật.</p>
        <div className="mt-4 space-y-3">{days.map(x=><div key={x.date} className="grid grid-cols-[4rem_1fr] gap-2 text-sm"><span>{x.label}</span><div><div className="h-3 rounded bg-stone-100"><div className="h-3 rounded bg-stone-700" style={{width:(100*x.revenue/max)+'%'}}/></div><p>{formatVnd(x.revenue)}</p></div></div>)}</div>
      </section>
      <section className="card mt-5 p-6"><h2 className="display text-2xl">Trạng thái đơn</h2><DataTable label="Thống kê trạng thái" rows={states} columns={[{key:'status',label:'Trạng thái'},{key:'count',label:'Số đơn'}]}/></section>
    </>)}</ManageShell>;
}
