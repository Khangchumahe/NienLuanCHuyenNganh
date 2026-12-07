import { useState, useEffect } from 'react';
import { ArrowRight, Search, Sparkles, Shirt } from 'lucide-react';
import { Link, navigate } from '../lib/router';
import { catalogPath, formatVnd, isProductId, fetchCatalog } from '../lib/catalogApi';
import { maxQuantity } from '../lib/cart';
import { useStore } from '../context/StoreContext';
import { useCatalog } from '../lib/useCatalog';
import ReviewsPanel from './ReviewsPanel';
import FavoriteButton from '../components/FavoriteButton';

export function CatalogImage({product, className=''}) {
  const [broken,setBroken]=useState(false);
  useEffect(()=>setBroken(false),[product.image]);
  return <div className={`flex items-center justify-center overflow-hidden bg-stone-100 ${className}`}>
    {product.image&&!broken?<img src={product.image} alt={product.name} loading="lazy" onError={()=>setBroken(true)} className="h-full w-full object-contain"/>:<div className="flex flex-col items-center gap-2 text-stone-500"><Shirt className="size-12" strokeWidth={1}/><span className="text-xs">Không có ảnh sản phẩm</span></div>}
  </div>;
}
function Price({product}) { return <p className="mt-2 font-semibold">{formatVnd(product.price)} {product.originalPrice!==null&&<del className="ml-2 text-xs font-normal text-stone-500">{formatVnd(product.originalPrice)}</del>}</p>; }
function Stock({value}) {return <span className={`text-xs ${value===0?'text-red-700':'text-stone-600'}`}>{value===null?'Chưa xác nhận tồn kho':value===0?'Hết hàng':`Tồn kho: ${value} chiếc`}</span>;}
function LiveCard({product:p}) {return <article className="card group overflow-hidden transition hover:-translate-y-1 hover:shadow-float"><Link to={`/product/${p.id}`} className="block">
  <CatalogImage product={p} className="aspect-[4/5]"/>
  <div className="p-5"><p className="eyebrow !text-[10px]">{p.category}</p><h3 className="display mt-2 text-xl">{p.name}</h3><Price product={p}/><p className="mt-2 text-xs text-stone-600">{p.material}</p><div className="mt-3 flex items-center justify-between"><Stock value={p.totalStock}/><ArrowRight className="size-4"/></div></div>
</Link><div className="px-5 pb-4 empty:hidden"><FavoriteButton product={p} compact/></div></article>;}
function Status({resource}) {return resource.loading?<p role="status" className="card p-8 text-sm">Đang tải dữ liệu từ SQLite…</p>:resource.error?<div role="alert" className="card p-6 text-sm text-red-800"><p>{resource.error}</p><button type="button" className="btn-outline mt-3" onClick={resource.reload}>Thử lại</button></div>:null;}
const PAGE_SIZE=24;
export function LiveHome(){
  const catalog=useCatalog('/api/products'), categories=useCatalog('/api/categories');
  return <div className="shell py-14">
    <section className="grid grid-cols-1 items-center gap-6 md:grid-cols-[1fr_1fr] md:gap-12 pb-12"><div><p className="eyebrow">AURA FASHION · Bộ sưu tập</p><h1 className="display mt-4 text-4xl md:text-6xl leading-tight">Phong cách của riêng bạn</h1><p className="mt-6 max-w-lg text-lg leading-7 text-stone-700">Khám phá trang phục, giá và tồn kho từ catalog cửa hàng. Stylist AURA hỗ trợ lựa chọn size và phối đồ.</p><div className="mt-8 flex flex-wrap gap-3"><Link to="/catalog" className="btn-primary">Xem sản phẩm <ArrowRight className="size-4"/></Link><Link to="/stylist" className="btn-outline"><Sparkles className="size-4"/> Hỏi Stylist</Link></div>{catalog.data&&<p className="mt-8 text-sm text-stone-600">{catalog.data.length} sản phẩm đang được công bố trên backend</p>}</div>
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">{catalog.data?.slice(0,2).map(p=><LiveCard key={p.id} product={p}/>)}<Status resource={catalog}/></div></section>
    <section className="border-t border-stone-200 pt-8"><h2 className="display text-3xl">Khám phá danh mục</h2><Status resource={categories}/><div className="mt-5 flex flex-wrap gap-2">{categories.data?.map(c=><Link key={c.id} to={`/catalog?cat=${c.id}`} className="btn-outline">{c.name}</Link>)}</div></section>
    <section className="mt-12"><h2 className="display mb-6 text-3xl">Sản phẩm trong cửa hàng</h2><div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 lg:gap-5">{catalog.data?.slice(0,8).map(p=><LiveCard key={p.id} product={p}/>)}</div>{catalog.data?.length===0&&<p>Catalog chưa có sản phẩm.</p>}</section>
  </div>;
}
export function LiveCatalog({query={}}){
  const category=isProductId(query.cat)?query.cat:'';
  const search=typeof query.q==='string'?query.q.slice(0,150):'';
  const [draft,setDraft]=useState(search), [sort,setSort]=useState('default'), [available,setAvailable]=useState(false),[page,setPage]=useState(1);
  useEffect(()=>{setDraft(search);setPage(1);},[category,search]);
  const categories=useCatalog('/api/categories'), resource=useCatalog(catalogPath({category,search}));
  const rows=(resource.data||[]).filter(p=>!available||p.totalStock>0);
  if(sort==='asc') rows.sort((a,b)=>(a.price??Infinity)-(b.price??Infinity));
  if(sort==='desc') rows.sort((a,b)=>(b.price??-1)-(a.price??-1));
  const pages=Math.max(1,Math.ceil(rows.length/PAGE_SIZE)), active=Math.min(page,pages);
  function change(nextCat,nextSearch){const q=new URLSearchParams();if(nextCat)q.set('cat',nextCat);if(nextSearch.trim())q.set('q',nextSearch.trim());navigate(`/catalog${q.size?'?'+q:''}`);}
  return <div className="shell py-10"><p className="eyebrow">Catalog · SQLite</p><h1 className="display mt-3 text-5xl">Sản phẩm AURA</h1><p className="mt-3 text-sm text-stone-600">Giá, màu sắc và tồn kho được lấy trực tiếp từ API Flask.</p>
    <form className="mt-8 flex flex-wrap gap-3" onSubmit={e=>{e.preventDefault();change(category,draft);}}><input aria-label="Tìm sản phẩm" className="field max-w-xl" value={draft} maxLength={150} onChange={e=>setDraft(e.target.value)} placeholder="Tên sản phẩm, chất liệu, phong cách"/><button className="btn-primary" type="submit"><Search className="size-4"/> Tìm kiếm</button></form>
    <Status resource={categories}/><nav aria-label="Danh mục sản phẩm" className="my-5 flex flex-wrap gap-2"><button onClick={()=>change('',search)} className={category?'btn-outline':'btn-primary'}>Tất cả</button>{categories.data?.map(c=><button key={c.id} onClick={()=>change(String(c.id),search)} className={String(c.id)===category?'btn-primary':'btn-outline'}>{c.name}</button>)}</nav>
    <div className="mb-5 flex flex-wrap gap-3 items-center justify-between border-y border-stone-200 py-4"><p className="text-sm">{resource.data?`${rows.length} sản phẩm`:'Đang kiểm tra catalog'}</p><div className="flex flex-wrap items-center gap-4"><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={available} onChange={e=>{setAvailable(e.target.checked);setPage(1);}}/> Chỉ còn hàng</label><select aria-label="Sắp xếp" className="field w-48" value={sort} onChange={e=>{setSort(e.target.value);setPage(1);}}><option value="default">Mặc định</option><option value="asc">Giá thấp đến cao</option><option value="desc">Giá cao đến thấp</option></select></div></div>
    <Status resource={resource}/>{resource.data&&rows.length===0&&<p className="card p-8">Không có sản phẩm khớp bộ lọc.</p>}
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 lg:gap-6 xl:grid-cols-4">{rows.slice((active-1)*PAGE_SIZE,active*PAGE_SIZE).map(p=><LiveCard key={p.id} product={p}/>)}</div>{rows.length>PAGE_SIZE&&<div className="mt-8 flex items-center justify-center gap-4"><button className="btn-outline" disabled={active<=1} onClick={()=>setPage(active-1)}>Trước</button><span className="text-sm">Trang {active}/{pages}</span><button className="btn-outline" disabled={active>=pages} onClick={()=>setPage(active+1)}>Sau</button></div>}
  </div>;
}
export function LiveDetail({params={}}){
  const id=params.id, resource=useCatalog(isProductId(id)?`/api/products/${id}`:null);
  const [variantId,setVariantId]=useState(null);
  const [quantity,setQuantity]=useState(1), [adding,setAdding]=useState(false), [cartError,setCartError]=useState('');
  const {addToCart,cart}=useStore();
  const p=resource.data, selected=p?.variants.find(v=>v.id===variantId);
  const inCart=cart.find(l=>l.variant_id===selected?.id)?.quantity??0;
  const available=Math.max(0,maxQuantity(selected)-inCart);
  async function add() {
    if(adding||!selected||!p) return;
    setAdding(true);setCartError('');
    try {
      const fresh=await fetchCatalog(`/api/products/${p.id}`,AbortSignal.timeout(15000));
      if(fresh.published!==true) throw Error('Không xác nhận được sản phẩm đang bán.');
      addToCart(fresh,selected.id,quantity);
      setQuantity(1);
    } catch(err){setCartError(err.message||'Không thể thêm vào giỏ.');}
    finally{setAdding(false);resource.reload();}
  }
  return <div className="shell py-10"><Link to="/catalog" className="link-underline text-sm">← Về danh mục</Link><div className="mt-6">{!isProductId(id)?<p role="alert" className="card p-6">ID sản phẩm không hợp lệ.</p>:<Status resource={resource}/>}</div>{p&&<>
    <div className="grid grid-cols-1 gap-6 md:grid-cols-2 md:gap-10"><CatalogImage product={p} className="aspect-[4/5] rounded-xl"/><div><p className="eyebrow">{p.category} · ID {p.id}</p><h1 className="display mt-4 text-4xl">{p.name}</h1><Price product={p}/><p className="mt-5 text-sm leading-6">{p.description}</p><dl className="mt-5 space-y-2 text-sm"><div><dt className="font-semibold">Chất liệu</dt><dd>{p.material||'Chưa có thông tin'}</dd></div><div><dt className="font-semibold">Phong cách</dt><dd>{p.style||'Chưa có thông tin'}</dd></div><div><dt className="font-semibold">Tồn kho tổng</dt><dd><Stock value={p.totalStock}/></dd></div></dl><h2 className="display mt-6 text-2xl">Chọn biến thể</h2>
      <div className="mt-3 grid grid-cols-2 gap-2">{p.variants.map(v=><button type="button" key={v.id} aria-pressed={selected?.id===v.id} className={`rounded-lg border p-3 text-left text-sm ${selected?.id===v.id?'border-stone-900 bg-stone-100':'border-stone-200'}`} disabled={adding} onClick={()=>{setVariantId(v.id);setQuantity(1);setCartError('');}}><span className="font-semibold">{v.color} · {v.size}</span><p className="mt-1"><Stock value={v.stock}/></p><p className="mt-1 break-all text-xs text-stone-500">{v.sku}</p></button>)}</div>{!p.variants.length&&<p className="mt-2 text-sm">Chưa có biến thể.</p>}
      {selected&&<p className="mt-3 text-sm">SKU đã chọn: <strong>{selected.sku}</strong> · <Stock value={selected.stock}/></p>}
      <div className="mt-5 flex flex-wrap items-center gap-3"><label className="text-sm">Số lượng <input aria-label="Số lượng mua" type="number" min={1} max={Math.max(1,available)} step={1} value={quantity} disabled={adding||available===0} onChange={e=>setQuantity(e.target.value===''?'':Number(e.target.value))} className="field ml-2 w-24"/></label><button type="button" disabled={adding||!selected||!Number.isInteger(quantity)||quantity<1||quantity>available||p.published===false||p.price===null} onClick={add} className="btn-primary">{adding?'Đang kiểm tra tồn kho…':'Thêm vào giỏ'}</button><Link to="/cart" className="btn-outline">Xem giỏ hàng</Link></div>
      {selected&&<p className="mt-2 text-xs">Đã có trong giỏ: {inCart}. Có thể thêm tối đa {available} chiếc theo tồn kho và giới hạn 20/biến thể.</p>}{cartError&&<p role="alert" className="mt-2 text-sm text-red-800">{cartError}</p>}
      <div className="mt-5 flex flex-wrap gap-3"><Link to={`/stylist?product_id=${p.id}&q=${encodeURIComponent(selected?`SKU ${selected.sku}: còn tồn kho không?`:`Tư vấn size cho ${p.name}`)}`} className="btn-primary"><Sparkles className="size-4"/> Hỏi Stylist</Link><FavoriteButton product={p}/></div><p className="mt-2 text-xs text-stone-600">Giá và tồn kho là dữ liệu tại thời điểm tải. Thêm vào giỏ không giữ kho; tạo đơn và thanh toán mô phỏng qua giỏ hàng.</p><button className="btn-outline mt-3" onClick={resource.reload}>Cập nhật tồn kho</button></div></div>
    <section className="card mt-8 p-6"><h2 className="display text-2xl">Bảng size từ catalog</h2><p className="mt-3 whitespace-pre-wrap text-sm leading-6">{p.sizeGuide||'Chưa có bảng size.'}</p></section>
    {p.published!==false&&<ReviewsPanel key={p.id} productId={p.id}/> }
  </>}</div>;
}
