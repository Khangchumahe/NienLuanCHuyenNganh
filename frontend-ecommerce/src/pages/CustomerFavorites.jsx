import {useAuth} from '../context/AuthContext';
import {useFavorites} from '../context/FavoriteContext';
import {Link} from '../lib/router';
import {formatVnd} from '../lib/catalogApi';
import {CatalogImage} from './LiveCatalog';

export default function CustomerFavorites(){
  const {user}=useAuth();
  const {products,loading,error,busy,change,refresh}=useFavorites();
  return <div className="shell py-10">
    <h1 className="display text-4xl">Sản phẩm yêu thích</h1>
    <p className="mt-3 text-sm text-stone-600">Danh sách lưu theo tài khoản khách hàng trong SQLite, không lưu trên trình duyệt. Chỉ hiển thị sản phẩm đang công bố.</p>
    {user?.role!=='CUSTOMER'?<p role="alert" className="mt-5">Chỉ dành cho CUSTOMER.</p>:<>
      <div className="mt-5 flex flex-wrap gap-3"><button type="button" className="btn-outline" disabled={busy||loading} onClick={refresh}>Cập nhật yêu thích</button><Link to="/catalog" className="btn-outline">Xem danh mục</Link></div>
      {error&&<p role="alert" className="mt-4 text-red-800">{error}</p>}
      {loading?<p role="status" className="mt-6">Đang tải yêu thích…</p>:products===null?null:products.length===0?<p className="card mt-6 p-6">Bạn chưa có sản phẩm yêu thích.</p>:<>
        <p className="mt-6 text-sm">{products.length} sản phẩm yêu thích</p>
        <section aria-label="Danh sách yêu thích" className="mt-3 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {products.map(p=><article key={p.id} className="card p-4">
            <Link to={'/product/'+p.id} className="block"><CatalogImage product={p} className="aspect-[4/3] rounded-lg"/><h2 className="mt-3 font-semibold">{p.name}</h2></Link>
            <p className="mt-2">{formatVnd(p.price)}</p>
            <button type="button" className="btn-outline mt-3" disabled={busy} onClick={()=>change(p.id,false)}>Bỏ yêu thích</button>
          </article>)}
        </section>
      </>}
    </>}
  </div>;
}
