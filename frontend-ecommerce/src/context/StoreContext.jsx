import { createContext, useCallback, useContext, useEffect, useMemo, useReducer, useState } from 'react';
import { getProduct } from '../data/products';
import { priceOrder } from '../lib/pricing';

const STORAGE_KEY = 'aura-fashion:v3-ui3';

const initialState = {
  cart: [],        // [{ key, id, size, color, qty }]
  wishlist: [],    // [productId]
  user: null,      // null = khách
  orders: [],      // đơn đã đặt trong phiên demo
  promo: null,
  delivery: 'courier',
};

function load() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    const data = raw ? JSON.parse(raw) : {};
    return { ...initialState, cart: Array.isArray(data.cart) ? data.cart : [], wishlist: Array.isArray(data.wishlist) ? data.wishlist : [], promo: null, delivery: 'courier' };
  } catch {
    return initialState;
  }
}

const lineKey = (id, size, color) => `${id}|${size ?? '-'}|${color ?? '-'}`;

function reducer(state, a) {
  switch (a.type) {
    case 'CART_ADD': {
      const key = lineKey(a.id, a.size, a.color);
      const existing = state.cart.find((l) => l.key === key);
      const cart = existing
        ? state.cart.map((l) => (l.key === key ? { ...l, qty: Math.min(9, l.qty + a.qty) } : l))
        : [...state.cart, { key, id: a.id, size: a.size, color: a.color, qty: a.qty }];
      return { ...state, cart };
    }
    case 'CART_QTY':
      return { ...state, cart: state.cart.map((l) => (l.key === a.key ? { ...l, qty: Math.max(1, Math.min(9, a.qty)) } : l)) };
    case 'CART_REMOVE':
      return { ...state, cart: state.cart.filter((l) => l.key !== a.key) };
    case 'CART_CLEAR':
      return { ...state, cart: [], promo: null };
    case 'PROMO':
      return { ...state, promo: a.code };
    case 'DELIVERY':
      return { ...state, delivery: a.id };
    case 'WISH':
      return { ...state, wishlist: state.wishlist.includes(a.id) ? state.wishlist.filter((x) => x !== a.id) : [...state.wishlist, a.id] };
    default:
      return state;
  }
}

const StoreContext = createContext(null);

export function StoreProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, undefined, load);
  const [toasts, setToasts] = useState([]);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify({cart: state.cart, wishlist: state.wishlist}));
      window.localStorage.removeItem('aura-fashion:v2-vi');
    } catch {
      /* private mode / quota → bỏ qua, ứng dụng vẫn chạy trong bộ nhớ */
    }
  }, [state]);

  const toast = useCallback((message) => {
    const id = Math.random().toString(36).slice(2);
    setToasts((t) => [...t.slice(-2), { id, message }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3200);
  }, []);

  // Prototype commerce is isolated from the real AuthProvider session.
  const tier = null;

  const pricing = useMemo(
    () => priceOrder(state.cart, { rate: tier?.rate ?? 0, tier: tier?.id ?? 0, promo: state.promo, deliveryId: state.delivery }),
    [state.cart, state.promo, state.delivery, tier],
  );

  const actions = useMemo(
    () => ({
      addToCart: (id, { size = null, color = null, qty = 1 } = {}) => {
        dispatch({ type: 'CART_ADD', id, size, color, qty });
        const p = getProduct(id);
        toast(`Đã thêm ${p?.name ?? 'sản phẩm'} vào giỏ hàng`);
      },
      setQty: (key, qty) => dispatch({ type: 'CART_QTY', key, qty }),
      removeFromCart: (key) => dispatch({ type: 'CART_REMOVE', key }),
      clearCart: () => dispatch({ type: 'CART_CLEAR' }),
      setPromo: (code) => dispatch({ type: 'PROMO', code }),
      setDelivery: (id) => dispatch({ type: 'DELIVERY', id }),
      toggleWish: (id) => {
        const had = state.wishlist.includes(id);
        dispatch({ type: 'WISH', id });
        toast(had ? 'Đã bỏ khỏi danh sách yêu thích' : 'Đã lưu vào bộ sưu tập riêng của bạn');
      },
    }),
    [state.wishlist, toast],
  );

  const value = useMemo(
    () => ({ ...state, tier, pricing, cartCount: pricing.count, toasts, toast, ...actions }),
    [state, tier, pricing, toasts, toast, actions],
  );

  return <StoreContext.Provider value={value}>{children}</StoreContext.Provider>;
}

export function useStore() {
  const ctx = useContext(StoreContext);
  if (!ctx) throw new Error('useStore phải được dùng bên trong <StoreProvider>');
  return ctx;
}
