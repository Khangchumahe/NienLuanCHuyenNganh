import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { CART_KEY, sanitizeCart, addCartItem, setCartQuantity } from '../lib/cart';
import { consumePurchasedCart } from '../lib/checkoutApi';

const StoreContext = createContext(null);
function load() {
  try { return sanitizeCart(JSON.parse(window.localStorage.getItem(CART_KEY) || '[]')); }
  catch { return []; }
}
export function StoreProvider({children}) {
  const [cart, setCart] = useState(load);
  const current = useRef(cart);
  const [toasts,setToasts] = useState([]);
  useEffect(()=>{
    try {
      window.localStorage.setItem(CART_KEY, JSON.stringify(cart));
      window.localStorage.removeItem('aura-fashion:v2-vi');
      window.localStorage.removeItem('aura-fashion:v3-ui3');
    } catch { /* Storage unavailable: cart remains in memory. */ }
  },[cart]);
  const toast=useCallback(message=>{
    const id=Math.random().toString(36).slice(2);
    setToasts(old=>[...old.slice(-2),{id,message}]);
    setTimeout(()=>setToasts(old=>old.filter(t=>t.id!==id)),3200);
  },[]);
  function commit(next) { current.current=next; setCart(next); }
  const addToCart=(product,variantId,quantity)=>{commit(addCartItem(current.current,product,variantId,quantity));toast('Đã thêm sản phẩm vào giỏ hàng');};
  const setQty=(product,variantId,quantity)=>commit(setCartQuantity(current.current,product,variantId,quantity));
  const removeFromCart=variantId=>commit(current.current.filter(l=>l.variant_id!==variantId));
  const clearCart=()=>commit([]);
  const consumeCheckout=snapshot=>{
    const next=consumePurchasedCart(current.current,snapshot);
    commit(next);
    try{window.localStorage.setItem(CART_KEY,JSON.stringify(next));return true;}catch{return false;}
  };
  return <StoreContext.Provider value={{cart,cartCount:cart.reduce((sum,l)=>sum+l.quantity,0),addToCart,setQty,removeFromCart,clearCart,consumeCheckout,toast,toasts}}>{children}</StoreContext.Provider>;
}
export function useStore() {
  const value=useContext(StoreContext);
  if (!value) throw Error('StoreProvider is required');
  return value;
}
