import { nativeUrl } from '../lib/nativePages';
import { Link } from '../lib/router';
export function NativeLink({path, children, className='link-underline'}) {
  return <a href={nativeUrl(path)} className={className}>{children}</a>;
}
export default function NativeFeature({ title, path='/' }) {
  return <div className="shell py-12">
    <p className="eyebrow">Tích hợp đang thực hiện</p>
    <h1 className="display mt-3 text-4xl">{title}</h1>
    <p className="mt-4 max-w-xl text-sm leading-6">React chưa kết nối đầy đủ. Mở giao diện Flask hiện có để sử dụng chức năng thật; dữ liệu không được tạo giả trong React.</p>
    <div className="mt-6 flex flex-wrap gap-3"><NativeLink path={path} className="btn-primary">Mở giao diện Flask (cổng 5000)</NativeLink><Link to="/catalog" className="btn-outline">Về danh mục React</Link></div>
  </div>;
}
