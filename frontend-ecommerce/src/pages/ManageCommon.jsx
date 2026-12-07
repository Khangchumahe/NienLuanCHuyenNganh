import {useEffect,useRef,useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {Link} from '../lib/router';
import {api,managementNav} from '../lib/managementApi';

export function useRemote(path){
  const {user}=useAuth();
  const [revision,setRevision]=useState(0),[state,setState]=useState(null);
  const uid=user?.id;
  useEffect(()=>{
    if(!path||!uid)return;
    let active=true;const controller=new AbortController();
    api(path,{signal:controller.signal}).then(data=>{if(active)setState({path,uid,revision,data});}).catch(e=>{if(active)setState({path,uid,revision,error:e.message});});
    return()=>{active=false;controller.abort();};
  },[path,uid,revision]);
  const current=state?.path===path&&state?.uid===uid&&state?.revision===revision?state:null;
  return {data:current?.data??null,error:current?.error??'',loading:!!path&&!current,reload:()=>setRevision(n=>n+1),revision};
}
export function useMutation(reload){
  const {csrfToken,busy:authBusy}=useAuth();
  const [busy,setBusy]=useState(false),[notice,setNotice]=useState(''),[error,setError]=useState('');
  const lock=useRef(false);
  async function run(path,method,body,onSuccess){
    if(lock.current||authBusy||!csrfToken)return;
    lock.current=true;setBusy(true);setNotice('');setError('');
    try{
      const result=await api(path,{method,body,csrfToken});
      setNotice(result.archived?'Backend đã lưu trữ (ẩn) sản phẩm.':result.message||'Backend đã xác nhận thay đổi.');
      onSuccess?.(result);
    }catch(e){setError(e.message);}
    finally{lock.current=false;setBusy(false);reload();}
  }
  return {busy:busy||authBusy,notice,error,run,setError};
}
export function ManageShell({title,children}){
  const {user}=useAuth();
  return <div className="shell py-8"><p className="eyebrow">AURA · Quản trị · {user.role}</p><h1 className="display mt-2 text-4xl">{title}</h1>
    <nav aria-label="Quản trị" className="my-5 flex flex-wrap gap-2">{managementNav(user.role).map(n=><Link key={n.to} to={n.to} className="btn-outline">{n.label}</Link>)}</nav>
    {children}</div>;
}
export function RemoteStatus({resource}){
  return resource.loading?<p role="status" className="card p-5">Đang tải dữ liệu từ Flask…</p>:resource.error?<div role="alert" className="card p-5 text-red-800">{resource.error}<button className="btn-outline ml-3" onClick={resource.reload}>Thử lại</button></div>:null;
}
export function MutationStatus({mutation}){
  return <>{mutation.notice&&<p role="status" className="my-3 text-sm">{mutation.notice}</p>}{mutation.error&&<p role="alert" className="my-3 text-sm text-red-800">{mutation.error}</p>}</>;
}
export function DataTable({columns,rows,label}){
  return <div className="overflow-x-auto"><table aria-label={label} className="w-full min-w-max text-left text-sm"><thead><tr>{columns.map(c=><th key={c.key} className="border-b p-3">{c.label}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={r.id??i} className="border-b border-stone-200">{columns.map(c=><td className="p-3 align-top" key={c.key}>{c.render?c.render(r):String(r[c.key]??'—')}</td>)}</tr>)}</tbody></table>{!rows.length&&<p className="p-4 text-sm">Không có dữ liệu.</p>}</div>;
}
