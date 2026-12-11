import {useRef, useState} from 'react';
import {DataTable, ManageShell, MutationStatus, RemoteStatus, useMutation, useRemote} from './ManageCommon';

const path = '/api/admin/stock-receipts';
const columns = [
  {key: 'reference', label: 'Số phiếu'}, {key: 'created_at', label: 'Giờ ghi nhận (UTC)'},
  {key: 'created_by', label: 'Người lập'}, {key: 'note', label: 'Ghi chú'},
  {key: 'items', label: 'Chi tiết', render: row => <ul>{row.items.map(item => <li key={item.sku}>{item.sku} +{item.quantity}</li>)}</ul>},
];

export default function StockReceipts() {
  const resource = useRemote(path);
  const mutation = useMutation(resource.reload);
  const nextId = useRef(1);
  const [reference, setReference] = useState('');
  const [note, setNote] = useState('');
  const [lines, setLines] = useState([{id: 0, sku: '', quantity: 1}]);
  function update(id, field, value) {
    setLines(current => current.map(line => line.id === id ? {...line, [field]: value} : line));
  }
  function submit(event) {
    event.preventDefault();
    const items = lines.map(({sku, quantity}) => ({sku, quantity: Number(quantity)}));
    mutation.run(path, 'POST', {reference, note, items}, () => {
      setReference(''); setNote(''); setLines([{id: nextId.current++, sku: '', quantity: 1}]);
    });
  }
  return <ManageShell title="Phiếu nhập kho">
    <MutationStatus mutation={mutation}/>
    <form onSubmit={submit} className="card mb-6 grid max-w-3xl gap-4 p-6">
      <h2 className="display text-2xl">Lập phiếu nhập</h2>
      <label>Số phiếu<input className="field" required maxLength={60} value={reference} onChange={e => setReference(e.target.value)}/></label>
      <label>Ghi chú<textarea className="field" maxLength={500} value={note} onChange={e => setNote(e.target.value)}/></label>
      {lines.map((line, index) => <fieldset key={line.id} className="grid gap-2 rounded border p-3 sm:grid-cols-[2fr_1fr_auto]">
        <legend className="px-1">Dòng {index + 1}</legend>
        <label>SKU<input className="field" required maxLength={100} value={line.sku} onChange={e => update(line.id, 'sku', e.target.value)}/></label>
        <label>Số lượng<input className="field" type="number" required min={1} max={100000} value={line.quantity} onChange={e => update(line.id, 'quantity', e.target.value)}/></label>
        {lines.length > 1 && <button type="button" className="btn-outline self-end" onClick={() => setLines(current => current.filter(item => item.id !== line.id))}>Xóa dòng {index + 1}</button>}
      </fieldset>)}
      <div className="flex flex-wrap gap-2">
        <button type="button" className="btn-outline" disabled={lines.length >= 30} onClick={() => {
          const id = nextId.current++;
          setLines(current => [...current, {id, sku: '', quantity: 1}]);
        }}>Thêm SKU</button>
        <button className="btn-primary" disabled={mutation.busy}>Ghi nhận nhập kho</button>
      </div>
    </form>
    <h2 className="display mb-3 text-2xl">100 phiếu gần nhất</h2>
    <RemoteStatus resource={resource}/>
    {resource.data && <DataTable rows={resource.data.receipts} columns={columns} label="Lịch sử phiếu nhập kho"/>}
  </ManageShell>;
}
