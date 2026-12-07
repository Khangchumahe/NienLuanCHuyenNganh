import { useEffect, useState } from 'react';
import { fetchCatalog } from './catalogApi';

export function useCatalog(path) {
  const [retry, setRetry] = useState(0);
  const [state, setState] = useState({path:null,retry:-1,data:null,error:''});
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    let active = true;
    const timer = setTimeout(()=>controller.abort(), 15000);
    fetchCatalog(path, controller.signal).then(data=>{
      if(active) setState({path,retry,data,error:''});
    }).catch(error=>{
      if(active) setState({path,retry,data:null,error:error.name==='AbortError'?'Backend phản hồi quá 15 giây.':error.message || 'Không kết nối được Flask.'});
    }).finally(()=>clearTimeout(timer));
    return ()=>{ active=false; clearTimeout(timer); controller.abort(); };
  }, [path,retry]);
  const current = path && state.path===path && state.retry===retry;
  return {data:current?state.data:null,error:current?state.error:'',loading:!!path&&!current,reload:()=>setRetry(n=>n+1)};
}
