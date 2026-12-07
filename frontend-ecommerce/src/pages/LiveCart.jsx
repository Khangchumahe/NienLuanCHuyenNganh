import { useState } from 'react';
import { Link } from '../lib/router';
import { useStore } from '../context/StoreContext';
import { useCatalog } from '../lib/useCatalog';
import { formatVnd } from '../lib/catalogApi';
import { quoteCart, maxQuantity } from '../lib/cart';
import { CatalogImage } from './LiveCatalog';
import PendingOrders from './PendingOrders';
import { useAuth } from '../context/AuthContext';

export default function CartPage() {
  const {cart,cartCount,setQty,removeFromCart,clearCart}=useStore();
  const {user,status}=useAuth();
  const resource=useCatalog(cart.length ? '/api/products' : null);
  const [error,setError]=useState('');
  const quote=resource.data ? quoteCart(cart,resource.data) : null;
  function change(item,qty) {
    setError('');
    try { setQty(item.product,item.variant_id,qty); }
    catch(err){setError(err.message);}
  }
  function remove(id){setError('');removeFromCart(id);}
  return <div className="shell py-10">
    <h1 className="display text-4xl">Giỏ hàng ({cartCount})</h1>
    <p className="mt-3 text-sm text-stone-600">Giỏ trên trình duyệt này, chưa đặt hàng và chưa giữ tồn kho. Không đồng bộ giỏ với giao diện Flask.</p>
    <PendingOrders/>
    {!cart.length ? <div className="card mt-6 p-8"><p>Giỏ hàng đang trống.</p><Link to="/catalog" className="btn-primary mt-4 inline-flex">Xem sản phẩm</Link></div> : <>
      <div className="mt-5 flex flex-wrap gap-3"><button type="button" className="btn-outline" onClick={()=>{setError('');resource.reload();}} disabled={resource.loading}>Cập nhật giá và tồn kho</button><button type="button" className="btn-outline" onClick={()=>{setError('');clearCart();}}>Xóa giỏ hàng</button><Link to="/catalog" className="btn-outline">Tiếp tục mua sắm</Link></div>
      {resource.loading && <p role="status" className="mt-4">Đang xác nhận catalog từ Flask…</p>}
      {resource.error && <p role="alert" className="mt-4 text-red-800">{resource.error} Không thể xác nhận giá và tồn kho.</p>}
      {error && <p role="alert" className="mt-4 text-red-800">{error}</p>}
      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <section className="card divide-y divide-stone-200">
          {(quote?.items ?? cart).map(item=><article key={item.variant_id} className="flex flex-wrap items-start gap-4 p-5">
            {item.product && <CatalogImage product={item.product} className="h-28 w-24 rounded-lg"/>}
            <div className="min-w-0 flex-1">
              <Link to={`/product/${item.product_id}`} className="font-semibold hover:underline">{item.product?.name ?? `Sản phẩm ID ${item.product_id}`}</Link>
              <p className="mt-1 text-xs">Biến thể ID {item.variant_id}{item.variant && ` · ${item.variant.sku} · ${item.variant.color} · ${item.variant.size}`}</p>
              <p className="mt-2 text-sm">Đơn giá: {formatVnd(item.price)}</p>
              <p className="text-xs text-stone-600">Tồn kho: {Number.isSafeInteger(item.variant?.stock) ? item.variant.stock : 'Chưa xác nhận'}</p>
              {item.issue && <p role="alert" className="mt-2 text-sm text-red-800">{item.issue}</p>}
              <div className="mt-3 flex flex-wrap items-center gap-3">
                <button type="button" className="btn-outline" aria-label={`Giảm số lượng biến thể ${item.variant_id}`} disabled={!quote||item.quantity<=1||item.quantity-1>maxQuantity(item.variant)} onClick={()=>change(item,item.quantity-1)}>−</button>
                <span aria-label="Số lượng">{item.quantity}</span>
                <button type="button" className="btn-outline" aria-label={`Tăng số lượng biến thể ${item.variant_id}`} disabled={!quote||!!item.issue||item.quantity>=maxQuantity(item.variant)} onClick={()=>change(item,item.quantity+1)}>+</button>
                {item.variant && item.quantity>maxQuantity(item.variant)&&maxQuantity(item.variant)>0 && <button type="button" className="btn-outline" onClick={()=>change(item,maxQuantity(item.variant))}>Điều chỉnh về {maxQuantity(item.variant)}</button>}
                <button type="button" className="text-sm underline" onClick={()=>remove(item.variant_id)}>Xóa</button>
              </div>
            </div>
            <p className="font-semibold">{formatVnd(item.subtotal)}</p>
          </article>)}
        </section>
        <aside className="card h-fit p-6">
          <h2 className="display text-2xl">Tạm tính</h2>
          <p className="mt-4 text-2xl font-semibold">{formatVnd(quote?.total)}</p>
          <p className="mt-3 text-xs leading-5 text-stone-600">Tổng giá bán hiện tại × số lượng. Backend sẽ tính lại và xác nhận tồn kho trong transaction khi tạo đơn.</p>
          {quote&&!quote.valid&&<p className="mt-3 text-sm text-red-800">Cần xử lý dòng hàng không hợp lệ trước khi đặt hàng.</p>}
          {quote?.valid&&cart.length&&status!=='loading'&&status!=='error'&&(!user||user.role==='CUSTOMER')?<Link to="/checkout" className="btn-primary mt-5 w-full">{user?'Tiến hành tạo đơn':'Đăng nhập để đặt hàng'}</Link>:<button type="button" disabled className="btn-primary mt-5 w-full">Chưa thể đặt hàng</button>}
          <p className="mt-3 text-xs">Sau khi tạo đơn thành công, hàng được chuyển sang đơn chờ thanh toán. Các sản phẩm thêm sau đó vẫn nằm trong giỏ.</p>
        </aside>
      </div>
    </>}
  </div>;
}
