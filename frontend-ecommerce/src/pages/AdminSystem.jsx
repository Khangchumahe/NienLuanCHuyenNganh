import {ManageShell,useRemote,useMutation,RemoteStatus,MutationStatus,DataTable} from './ManageCommon';
export default function AdminSystem(){
  const stats=useRemote('/api/admin/stats'),usage=useRemote('/api/admin/llm-usage');
  const refresh=()=>{stats.reload();usage.reload();};
  const m=useMutation(refresh),s=stats.data?.stats,d=usage.data?.days;
  const vectors=stats.data?.catalog_vectors;
  return <ManageShell title="Thống kê SQL & RAG">
    <div className="flex flex-wrap gap-3"><button className="btn-outline" disabled={m.busy} onClick={refresh}>Tải lại thống kê</button><button className="btn-primary" disabled={m.busy} onClick={()=>{if(window.confirm('Đồng bộ lại chỉ mục RAG từ SQL?'))m.run('/api/admin/rag/reindex','POST',{});}}>Đồng bộ RAG</button></div><MutationStatus mutation={m}/><RemoteStatus resource={stats}/><RemoteStatus resource={usage}/>
    {vectors&&<section className="card mt-5 p-5">
      <h2 className="display text-2xl">Chỉ mục vector sản phẩm</h2>
      {vectors.model
        ? <p className="mt-2">{vectors.model} · Đã lập chỉ mục {vectors.indexed}/{vectors.published} sản phẩm đang bán</p>
        : <p className="mt-2">Đang dùng truy xuất từ khóa. Đặt AURA_EMBEDDING_MODEL để bật truy xuất ngữ nghĩa.</p>}
    </section>}
    {s&&<section className="card p-5 mt-5"><h2 className="display text-2xl">Cơ sở dữ liệu và trigger</h2><p className="mt-3">Sản phẩm: {s.total_products} · Biến thể: {s.total_variants} · Đơn: {s.total_orders}</p><h3 className="font-semibold mt-5">Nhật ký trạng thái gần đây</h3><DataTable label="Nhật ký đơn" rows={s.recent_status_logs??[]} columns={[{key:'order_id',label:'ID đơn'},{key:'old_status',label:'Trước'},{key:'new_status',label:'Sau'},{key:'changed_at',label:'Thời gian'}]}/><h3 className="font-semibold mt-5">Nhật ký kho gần đây</h3><DataTable label="Nhật ký kho" rows={s.recent_inventory_logs??[]} columns={[{key:'variant_id',label:'SKU ID'},{key:'change_quantity',label:'Thay đổi'},{key:'remaining_stock',label:'Còn lại'},{key:'reason',label:'Lý do'},{key:'created_at',label:'Ngày'}]}/></section>}
    {Array.isArray(d)&&<section className="card p-5 mt-5"><h2 className="display text-2xl">Sử dụng LLM (tối đa 90 ngày có dữ liệu)</h2><p className="text-sm mt-2">Số token ước tính.</p><DataTable label="LLM usage" rows={d} columns={['usage_date','calls','logical_requests','llm_requests','rules_responses','degraded_responses','cache_hits','errors','circuit_open_count','input_tokens_est','output_tokens_est','degraded_rate'].map(k=>({key:k,label:k,render:k==='degraded_rate'?r=>typeof r[k]==='number'?(r[k]*100).toFixed(1)+'%':'—':undefined}))}/></section>}
  </ManageShell>;
}
