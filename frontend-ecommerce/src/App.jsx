import { RouterProvider, Redirect, useMatch, useRoute } from './lib/router';
import { StoreProvider } from './context/StoreContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import SessionAccount, { PendingCheckout } from './pages/SessionAccount';
import Layout from './components/Layout';

import { LiveHome, LiveCatalog, LiveDetail } from './pages/LiveCatalog';
import ProductDetailPage from './pages/ProductDetailPage';
import WishlistPage from './pages/WishlistPage';
import RunwayPage from './pages/RunwayPage';
import ChatbotWidget from './pages/ChabotWidget';
import LoginPage from './pages/LoginPage';
import NotFoundPage from './pages/NotFoundPage';

/**
 * Bảng route của toàn site.
 *   auth: true → cần đăng nhập (chưa đăng nhập sẽ chuyển sang /login rồi quay lại)
 *   bare: true → không dùng header/footer (màn hình đăng nhập)
 * Thêm trang mới = thêm một dòng ở đây.
 */
const ROUTES = [
  { path: '/', component: LiveHome },
  { path: '/catalog', component: LiveCatalog },
  { path: '/product/:id', component: ProductRoute },
  { path: '/cart', component: () => <PendingCheckout title="Giỏ hàng" /> },
  { path: '/wishlist', component: WishlistPage },
  { path: '/runway', component: RunwayPage },
  { path: '/stylist', component: ChatbotWidget },
  { path: '/login', component: LoginPage, bare: true },
  { path: '/account', component: SessionAccount, auth: true },
  { path: '/profile', component: () => <SessionAccount profile />, auth: true },
  { path: '/order', component: () => <PendingCheckout title="Đơn hàng" />, auth: true },
  { path: '/order/:id', component: () => <PendingCheckout title="Đơn hàng" />, auth: true },
];

function ProductRoute(props) {
  return /^\d+$/.test(props.params.id) ? <LiveDetail {...props} /> : <ProductDetailPage {...props} />;
}

function Routes() {
  const match = useMatch(ROUTES);
  const { path, query } = useRoute();
  const { user, status, error, refresh } = useAuth();

  if (!match) return <Layout><NotFoundPage /></Layout>;

  const { route, params } = match;
  if (route.auth && status === 'loading') return <Layout><p className="shell py-12" role="status">Đang kiểm tra phiên đăng nhập…</p></Layout>;
  if (route.auth && status === 'error') return <Layout><div className="shell py-12"><p role="alert">{error}</p><button className="btn-outline mt-4" onClick={refresh}>Thử lại</button></div></Layout>;
  if (route.auth && !user) return <Redirect to={`/login?next=${encodeURIComponent(path)}`} />;

  const Page = route.component;
  return (
    <Layout bare={route.bare}>
      {!['/', '/catalog', '/stylist', '/login', '/account', '/profile', '/cart', '/order', '/order/:id'].includes(route.path) && !(route.path === '/product/:id' && /^\d+$/.test(params.id)) && <div className="shell pt-4"><p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">Trang prototype: dữ liệu mô phỏng, chưa kết nối nghiệp vụ backend.</p></div>}
      <Page params={params} query={query} />
    </Layout>
  );
}

export default function App() {
  return (
    <AuthProvider><StoreProvider>
      <RouterProvider>
        <div className="bg-amber-50 px-4 py-2 text-center text-xs text-amber-900" role="note">
          BẢN DEMO: Catalog, Stylist và xác thực dùng API Flask. Hồ sơ chỉ đọc; giỏ hàng, đặt hàng và thanh toán chưa tích hợp. Chỉ dùng tài khoản thử nghiệm.
        </div>
        <Routes />
      </RouterProvider>
    </StoreProvider></AuthProvider>
  );
}
