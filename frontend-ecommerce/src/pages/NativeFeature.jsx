import { nativeUrl } from '../lib/nativePages';
import { Link } from '../lib/router';
export function NativeLink({path, children, className='link-underline'}) {
  return <a href={nativeUrl(path)} className={className}>{children}</a>;
}
export default function NativeFeature({ title, path='/' }) {
  return <div className="shell py-12">
    <p className="eyebrow">Tích hợp đang thực hiện</p>
    <h1 className="display mt-3 text-4xl">{title}</h1>
    <p className="mt-4 max-w-xl text-sm leading-6">Chức năng này hiện có trên trang cửa hàng.</p>
    <div className="mt-6 flex flex-wrap gap-3"><NativeLink path={path} className="btn-primary">Mở cửa hàng</NativeLink><Link to="/catalog" className="btn-outline">Về danh mục</Link></div>
  </div>;
}
