import {useState} from 'react';
import {formatVnd} from '../lib/catalogApi';
import {DataTable, ManageShell, MutationStatus, RemoteStatus, useMutation, useRemote} from './ManageCommon';

const path = '/api/admin/coupons';
const blank = {code: '', kind: 'PERCENT', value: '', minimum: 0, usage_limit: '', active: true};

export default function ManageCoupons() {
  const resource = useRemote(path);
  const mutation = useMutation(resource.reload);
  const [form, setForm] = useState(blank);
  const [editing, setEditing] = useState(null);
  const update = (key, value) => setForm(current => ({...current, [key]: value}));
  function reset() { setForm(blank); setEditing(null); }
  function save(event) {
    event.preventDefault();
    const body = {...form, value: Number(form.value), minimum: Number(form.minimum),
      usage_limit: form.usage_limit === '' ? null : Number(form.usage_limit)};
    mutation.run(editing ? path + '/' + editing : path, editing ? 'PUT' : 'POST', body, reset);
  }
  const columns = [
    {key: 'code', label: 'Mã'}, {key: 'value', label: 'Mức giảm', render: row => row.kind === 'PERCENT' ? row.value + '%' : formatVnd(row.value)},
    {key: 'minimum', label: 'Đơn tối thiểu', render: row => formatVnd(row.minimum)},
    {key: 'used', label: 'Lượt đã dùng', render: row => row.used + (row.usage_limit ? ' / ' + row.usage_limit : '')},
    {key: 'active', label: 'Trạng thái', render: row => row.active ? 'Đang bật' : 'Đã tắt'},
    {key: 'action', label: 'Thao tác', render: row => <button className="btn-outline" type="button" disabled={mutation.busy} onClick={() => {
      const {code, kind, value, minimum, usage_limit, active} = row;
      setForm({code, kind, value, minimum, usage_limit: usage_limit ?? '', active: Boolean(active)});
      setEditing(row.id);
    }}>Sửa {row.code}</button>},
  ];
  return <ManageShell title="Quản lý coupon">
    <RemoteStatus resource={resource}/>
    <MutationStatus mutation={mutation}/>
    {resource.data && <DataTable rows={resource.data.coupons} columns={columns} label="Danh sách coupon"/>}
    <form onSubmit={save} className="card mt-5 grid max-w-2xl gap-4 p-6">
      <h2 className="display text-2xl">{editing ? 'Sửa coupon' : 'Tạo coupon'}</h2>
      <label>Mã coupon<input className="field" required minLength={3} maxLength={32} value={form.code} onChange={e => update('code', e.target.value)}/></label>
      <label>Loại giảm giá<select className="field" value={form.kind} onChange={e => update('kind', e.target.value)}>
        <option value="PERCENT">Phần trăm</option><option value="FIXED">Số tiền cố định</option>
      </select></label>
      <label>Mức giảm ({form.kind === 'PERCENT' ? '%' : '₫'})<input className="field" type="number" required min={1} max={form.kind === 'PERCENT' ? 100 : 1e12} value={form.value} onChange={e => update('value', e.target.value)}/></label>
      <label>Đơn tối thiểu (₫)<input className="field" type="number" required min={0} max={1e12} value={form.minimum} onChange={e => update('minimum', e.target.value)}/></label>
      <label>Giới hạn lượt dùng<input className="field" type="number" min={1} max={1e6} placeholder="Không giới hạn" value={form.usage_limit} onChange={e => update('usage_limit', e.target.value)}/></label>
      <label className="flex items-center gap-2"><input type="checkbox" checked={form.active} onChange={e => update('active', e.target.checked)}/> Kích hoạt</label>
      <div className="flex gap-2"><button className="btn-primary" disabled={mutation.busy}>Lưu coupon</button>
        {editing && <button type="button" className="btn-outline" onClick={reset}>Hủy chỉnh sửa</button>}</div>
    </form>
  </ManageShell>;
}
