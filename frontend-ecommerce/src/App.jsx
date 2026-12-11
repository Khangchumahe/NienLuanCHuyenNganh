import { RouterProvider, Redirect, useMatch, useRoute } from './lib/router';
import { StoreProvider } from './context/StoreContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import SessionAccount from './pages/SessionAccount';
import CustomerFavorites from './pages/CustomerFavorites';
import {FavoriteProvider} from './context/FavoriteContext';
import CartPage from './pages/LiveCart';
import CheckoutPage from './pages/CheckoutPage';
import CheckoutOrder from './pages/CheckoutOrder';
import CustomerOrders from './pages/CustomerOrders';
import Layout from './components/Layout';
import AdminDashboard from './pages/AdminDashboard';
import ManageProducts from './pages/ManageProducts';
import ManageVariants from './pages/ManageVariants';
import {ManageOrders,ManageOrderDetail} from './pages/ManageOrders';
import AdminSystem from './pages/AdminSystem';
import AddressBook from './pages/AddressBook';
import ManageCoupons from './pages/ManageCoupons';
import StockReceipts from './pages/StockReceipts';

import { LiveHome, LiveCatalog, LiveDetail } from './pages/LiveCatalog';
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
  { path: '/product/:id', component: LiveDetail },
  { path: '/cart', component: CartPage },
  { path: '/checkout', component: CheckoutPage, auth: true },
  { path: '/wishlist', component: CustomerFavorites, auth: true },
  { path: '/stylist', component: ChatbotWidget },
  { path: '/login', component: LoginPage, bare: true },
  { path: '/account', component: SessionAccount, auth: true },
  { path: '/profile', component: () => <SessionAccount profile />, auth: true },
  { path: '/addresses', component: AddressBook, auth: true, roles: ['CUSTOMER'] },
  { path: '/manage/coupons', component: ManageCoupons, auth: true, roles: ['ADMIN'] },
  { path: '/manage/stock-receipts', component: StockReceipts, auth: true, roles: ['ADMIN', 'STAFF'] },
  { path: '/order', component: CustomerOrders, auth: true },
  { path: '/order/:id', component: CheckoutOrder, auth: true },
  { path: '/admin/dashboard', component: AdminDashboard, auth:true, roles:['ADMIN'] },
  { path: '/admin/system', component: AdminSystem, auth:true, roles:['ADMIN'] },
  { path: '/manage/products', component: ManageProducts, auth:true, roles:['ADMIN','STAFF'] },
  { path: '/manage/products/:id/variants', component: ManageVariants, auth:true, roles:['ADMIN','STAFF'] },
  { path: '/manage/orders', component: ManageOrders, auth:true, roles:['ADMIN','STAFF'] },
  { path: '/manage/orders/:id', component: ManageOrderDetail, auth:true, roles:['ADMIN','STAFF'] },
];

function Routes() {
  const match = useMatch(ROUTES);
  const { path, query } = useRoute();
  const { user, status, error, refresh } = useAuth();

  if (!match) return <Layout><NotFoundPage /></Layout>;

  const { route, params } = match;
  if (route.auth && status === 'loading') return <Layout><p className="shell py-12" role="status">Đang kiểm tra phiên đăng nhập…</p></Layout>;
  if (route.auth && status === 'error') return <Layout><div className="shell py-12"><p role="alert">{error}</p><button className="btn-outline mt-4" onClick={refresh}>Thử lại</button></div></Layout>;
  if (route.auth && !user) return <Redirect to={`/login?next=${encodeURIComponent(path)}`} />;

  if(route.roles&&!route.roles.includes(user?.role))return <Layout><div className="shell py-12"><h1 className="display text-3xl">Không có quyền truy cập</h1><p role="alert" className="mt-3">Chức năng không dành cho vai trò hiện tại.</p></div></Layout>;
  const Page = route.component;
  return (
    <Layout bare={route.bare}>
      <Page params={params} query={query} />
    </Layout>
  );
}

export default function App() {
  return (
    <AuthProvider><StoreProvider>
      <RouterProvider>
        <FavoriteProvider><Routes /></FavoriteProvider>
      </RouterProvider>
    </StoreProvider></AuthProvider>
  );
}
