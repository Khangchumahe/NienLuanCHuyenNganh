import {useEffect,useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {profileBody} from '../lib/authApi';

export default function ProfileEditor() {
  const {user,busy,saveProfile}=useAuth();
  const [name,setName]=useState(user.name);
  const [phone,setPhone]=useState(user.phone);
  const [notice,setNotice]=useState('');
  const [failure,setFailure]=useState('');
  useEffect(()=>{setName(user.name);setPhone(user.phone);},[user.id,user.name,user.phone]);
  const changed=name!==user.name||phone!==user.phone;
  async function submit(event){
    event.preventDefault();
    if(busy||!changed)return;
    setNotice('');setFailure('');
    try {
      profileBody({name,phone});
      await saveProfile({name,phone});
      setNotice('Đã cập nhật hồ sơ từ SQLite.');
    } catch(err){setFailure(err.message||'Chưa xác nhận được cập nhật. Hãy kiểm tra lại phiên.');}
  }
  function reset(){setName(user.name);setPhone(user.phone);setFailure('');setNotice('');}
  return <section className="card mt-6 max-w-2xl p-8">
    <h2 className="display text-2xl">Cập nhật hồ sơ</h2>
    <p className="mt-3 text-sm text-stone-600">Chỉ sửa họ tên và điện thoại theo API hiện có. Email, ID và vai trò chỉ đọc. Chỉ dùng thông tin thử nghiệm.</p>
    <form onSubmit={submit} className="mt-5 space-y-4">
      <label className="block text-sm">Họ tên<input className="field mt-1" autoComplete="name" required maxLength={120} value={name} disabled={busy} onChange={e=>{setName(e.target.value);setNotice('');setFailure('');}}/></label>
      <label className="block text-sm">Điện thoại<input className="field mt-1" type="tel" autoComplete="tel" maxLength={30} value={phone} disabled={busy} onChange={e=>{setPhone(e.target.value);setNotice('');setFailure('');}}/></label>
      {notice&&<p role="status" className="text-sm text-green-800">{notice}</p>}
      {failure&&<p role="alert" className="text-sm text-red-800">{failure}</p>}
      <div className="flex flex-wrap gap-3"><button type="submit" disabled={busy||!changed} className="btn-primary">{busy?'Đang lưu…':'Lưu hồ sơ'}</button><button type="button" disabled={busy||!changed} onClick={reset} className="btn-outline">Hoàn tác chỉnh sửa</button></div>
    </form>
  </section>;
}
