import { Heart } from 'lucide-react';
import { Link } from '../lib/router';
import { useStore } from '../context/StoreContext';
import { getProduct } from '../data/products';
import ProductCard from '../components/ProductCard';
import { Breadcrumb, EmptyState } from '../components/ui';

export default function WishlistPage() {
  const { wishlist } = useStore();
  const items = wishlist.map(getProduct).filter(Boolean);

  return (
    <div className="shell pt-7">
      <Breadcrumb items={[{ label: 'Bộ sưu tập', to: '/' }, { label: 'Yêu thích' }]} />
      <h1 className="display mb-8 mt-4 text-5xl">Tuyển chọn riêng <span className="text-2xl text-zinc-700">({items.length})</span></h1>
      {items.length ? (
        <div className="grid grid-cols-3 gap-6 xl:grid-cols-4">{items.map((p) => <ProductCard key={p.id} product={p} compact />)}</div>
      ) : (
        <EmptyState icon={Heart} title="Chưa có sản phẩm nào được lưu" text="Nhấn vào biểu tượng trái tim trên bất kỳ sản phẩm nào để lưu lại xem sau.">
          <Link to="/catalog" className="btn-primary">Khám phá sản phẩm</Link>
        </EmptyState>
      )}
    </div>
  );
}
