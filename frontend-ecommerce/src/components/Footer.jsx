import { Link } from '../lib/router';
export default function Footer() {
  return <footer className="no-print mt-20 border-t border-stone-200 bg-stone-100/60">
    <div className="shell py-10">
      <p className="eyebrow-ink">AURA FASHION</p>
      <p className="mt-2 text-sm text-stone-600">Thời trang và tư vấn phong cách cùng AURA Stylist.</p>
      <nav className="mt-5 flex flex-wrap gap-5 text-sm" aria-label="Liên kết hỗ trợ">
        <Link to="/catalog">Sản phẩm</Link>
        <Link to="/stylist?q=Ch%C3%ADnh%20s%C3%A1ch%20%C4%91%E1%BB%95i%20tr%E1%BA%A3%20th%E1%BA%BF%20n%C3%A0o%3F">Hỏi chính sách đổi trả</Link>
        <Link to="/stylist?q=Ch%C3%ADnh%20s%C3%A1ch%20mi%E1%BB%85n%20ph%C3%AD%20v%E1%BA%ADn%20chuy%E1%BB%83n%3F">Hỏi chính sách vận chuyển</Link>
      </nav>
    </div>
  </footer>;
}
