import { RouterProvider, Redirect, useMatch, useRoute } from './lib/router';
import { StoreProvider, useStore } from './context/StoreContext';
import Layout from './components/Layout';

import { LiveHome, LiveCatalog, LiveDetail } from './pages/LiveCatalog';
import ProductDetailPage from './pages/ProductDetailPage';
import CartPage from './pages/CartPage';
import WishlistPage from './pages/WishlistPage';
import RunwayPage from './pages/RunwayPage';
import ChatbotWidget from './pages/ChabotWidget';
import LoginPage from './pages/LoginPage';
import AccountPage from './pages/AccountPage';
import ProfilePage from './pages/ProfilePage';
import OrderPage from './pages/OrderPage';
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
  { path: '/cart', component: CartPage },
  { path: '/wishlist', component: WishlistPage },
  { path: '/runway', component: RunwayPage },
  { path: '/stylist', component: ChatbotWidget },
  { path: '/login', component: LoginPage, bare: true },
  { path: '/account', component: AccountPage, auth: true },
  { path: '/profile', component: ProfilePage, auth: true },
  { path: '/order', component: OrderPage },
  { path: '/order/:id', component: OrderPage },
];

function ProductRoute(props) {
  return /^\d+$/.test(props.params.id) ? <LiveDetail {...props} /> : <ProductDetailPage {...props} />;
}

function Routes() {
  const match = useMatch(ROUTES);
  const { path, query } = useRoute();
  const { user } = useStore();

  if (!match) return <Layout><NotFoundPage /></Layout>;

  const { route, params } = match;
  if (route.auth && !user) return <Redirect to={`/login?next=${encodeURIComponent(path)}`} />;

  const Page = route.component;
  return (
    <Layout bare={route.bare}>
      {!['/', '/catalog', '/stylist'].includes(route.path) && !(route.path === '/product/:id' && /^\d+$/.test(params.id)) && <div className="shell pt-4"><p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">Trang prototype: dữ liệu mô phỏng, chưa kết nối nghiệp vụ backend.</p></div>}
      <Page params={params} query={query} />
    </Layout>
  );
}

export default function App() {
  return (
    <StoreProvider>
      <RouterProvider>
        <div className="bg-amber-50 px-4 py-2 text-center text-xs text-amber-900" role="note">
          BẢN DEMO: Trang chủ, catalog, chi tiết sản phẩm và Stylist dùng API thật. Giỏ hàng, tài khoản, sàn diễn và đặt hàng vẫn là prototype. Không nhập thông tin thật hoặc thanh toán thật.
        </div>
        <Routes />
      </RouterProvider>
    </StoreProvider>
  );
}
