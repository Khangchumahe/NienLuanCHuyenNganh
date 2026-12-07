import {createContext,useContext,useEffect,useRef,useState} from 'react';
import {useAuth} from './AuthContext';
import {useRoute} from '../lib/router';
import {readFavorites,setFavorite} from '../lib/favoriteApi';
const FavoriteContext=createContext(null);
export function FavoriteProvider({children}){
  const {user,status,csrfToken,busy:authBusy}=useAuth();
  const {path}=useRoute();
  const uid=status==='authenticated'&&user?.role==='CUSTOMER'?user.id:null;
  const [revision,setRevision]=useState(0);
  const [state,setState]=useState(null);
  const [mutation,setMutation]=useState(null);
  const lock=useRef(false);
  const activeOwner=useRef(uid);
  useEffect(()=>{activeOwner.current=uid;},[uid]);
  useEffect(()=>{
    if(!uid)return;
    let active=true;
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),15000);
    readFavorites({signal:controller.signal}).then(products=>{
      if(active)setState({uid,path,revision,products});
    }).catch(err=>{
      if(active)setState({uid,path,revision,error:err.message});
    }).finally(()=>clearTimeout(timer));
    return()=>{active=false;clearTimeout(timer);controller.abort();};
  },[uid,path,revision]);
  const current=uid&&state?.uid===uid&&state.path===path&&state.revision===revision?state:null;
  const pending=!!(mutation?.busy);
  const error=mutation?.uid===uid&&mutation?.path===path?mutation.error:'';
  function refresh(){if(!lock.current){setMutation(null);setRevision(n=>n+1);}}
  async function change(id,wanted){
    if(!uid||!csrfToken||authBusy||lock.current||!current?.products)return;
    lock.current=true;setMutation({uid,path,busy:true,error:''});
    try{await setFavorite(id,wanted,csrfToken);}
    catch(err){if(activeOwner.current===uid)setMutation({uid,path,busy:true,error:err.message});}
    finally{
      lock.current=false;
      setMutation(old=>old?.uid===uid?{...old,busy:false}:null);
      // Read back server-owned list after both success and failure; no optimistic mutation.
      setRevision(n=>n+1);
    }
  }
  return <FavoriteContext.Provider value={{products:current?.products??null,loading:!!uid&&!current,error:current?.error||error,busy:pending||authBusy,refresh,change}}>{children}</FavoriteContext.Provider>;
}
export function useFavorites(){
  const value=useContext(FavoriteContext);
  if(!value)throw Error('FavoriteProvider is required');
  return value;
}
