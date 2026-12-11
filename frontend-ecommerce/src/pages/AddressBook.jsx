import {useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {Link} from '../lib/router';
import {MutationStatus, RemoteStatus, useMutation, useRemote} from './ManageCommon';

export default function AddressBook() {
  const {user} = useAuth();
  return <AddressForm key={user.id} defaultName={user.name} defaultPhone={user.phone}/>;
}

function AddressForm({defaultName, defaultPhone}) {
  const path = '/api/customer/addresses';
  const resource = useRemote(path);
  const mutation = useMutation(resource.reload);
  const [editing, setEditing] = useState(null);
  const blank = {label: '', name: defaultName, phone: defaultPhone || '', address: '', is_default: false};
  const [form, setForm] = useState(blank);
  const update = (key, value) => setForm(current => ({...current, [key]: value}));
  function reset() { setForm(blank); setEditing(null); }
  function save(event) {
    event.preventDefault();
    mutation.run(editing ? path + '/' + editing : path, editing ? 'PUT' : 'POST', form, reset);
  }

  return <div className="shell py-10">
    <h1 className="display text-4xl">Sổ địa chỉ</h1>
    <Link to="/account" className="btn-outline my-4 inline-flex">Về tài khoản</Link>
    <RemoteStatus resource={resource}/>
    <MutationStatus mutation={mutation}/>
    {resource.data?.addresses.map(row => <section className="card my-3 p-5" key={row.id}>
      <h2 className="font-semibold">{row.label} {row.is_default ? '· Mặc định' : ''}</h2>
      <p>{row.name} · {row.phone}</p><p className="break-words">{row.address}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" className="btn-outline" disabled={mutation.busy}
          onClick={() => { setEditing(row.id); setForm({...row, is_default: Boolean(row.is_default)}); }}>Sửa địa chỉ</button>
        {!row.is_default && <button type="button" className="btn-outline" disabled={mutation.busy}
          onClick={() => mutation.run(path + '/' + row.id, 'PUT', {...row, is_default: true}, reset)}>Đặt mặc định</button>}
        <button type="button" className="btn-outline" disabled={mutation.busy}
          onClick={() => {
            if (window.confirm('Xóa địa chỉ ' + row.label + '?')) mutation.run(path + '/' + row.id, 'DELETE', undefined, reset);
          }}>Xóa địa chỉ</button>
      </div>
    </section>)}
    <form onSubmit={save} className="card mt-5 max-w-2xl space-y-4 p-6">
      <h2 className="display text-2xl">{editing ? 'Sửa địa chỉ' : 'Thêm địa chỉ'}</h2>
      <label className="block">Tên gợi nhớ<input className="field" required maxLength={60} value={form.label} onChange={e => update('label', e.target.value)}/></label>
      <label className="block">Người nhận<input className="field" required minLength={2} maxLength={120} value={form.name} onChange={e => update('name', e.target.value)}/></label>
      <label className="block">Điện thoại<input className="field" type="tel" required maxLength={30} value={form.phone} onChange={e => update('phone', e.target.value)}/></label>
      <label className="block">Địa chỉ giao hàng<textarea className="field" required minLength={5} maxLength={300} value={form.address} onChange={e => update('address', e.target.value)}/></label>
      <label className="flex items-center gap-2"><input type="checkbox" checked={form.is_default} onChange={e => update('is_default', e.target.checked)}/> Đặt làm mặc định</label>
      <button className="btn-primary" disabled={mutation.busy}>Lưu địa chỉ</button>
      {editing && <button type="button" className="btn-outline ml-2" onClick={reset}>Hủy chỉnh sửa</button>}
    </form>
  </div>;
}
