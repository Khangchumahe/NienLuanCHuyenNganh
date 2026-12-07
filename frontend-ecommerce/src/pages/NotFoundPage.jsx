import { Link } from '../lib/router';

export default function NotFoundPage() {
  return (
    <div className="shell flex flex-col items-center py-32 text-center">
      <p className="eyebrow mb-3">Lỗi 404</p>
      <h1 className="display text-6xl">Salon này không tồn tại</h1>
      <p className="mt-4 max-w-md text-sm leading-6 text-zinc-700">Trang bạn tìm đã được chuyển đi, hoặc chưa từng tồn tại. Hãy để chúng tôi đưa bạn trở lại bộ sưu tập.</p>
      <div className="mt-8 flex gap-3">
        <Link to="/" className="btn-primary">Về trang chủ</Link>
        <Link to="/catalog" className="btn-outline">Khám phá sản phẩm</Link>
      </div>
    </div>
  );
}
