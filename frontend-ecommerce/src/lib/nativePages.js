// Links to existing Flask pages in the local development setup.
export function nativeUrl(path) {
  if (!/^\/(?:customer|admin\/dashboard|staff\/(?:products|orders)|products\/[1-9]\d*)?$/.test(path)) throw new Error('Unknown Flask page');
  return new URL(path, 'http://127.0.0.1:5000').href;
}
export function managementLinks(role) {
  return [
    ...(role === 'ADMIN' ? [{label:'Dashboard quản trị', path:'/admin/dashboard'}] : []),
    ...(['ADMIN','STAFF'].includes(role) ? [{label:'Quản lý sản phẩm và tồn kho',path:'/staff/products'},{label:'Quản lý đơn hàng',path:'/staff/orders'}] : []),
    ...(role === 'CUSTOMER' ? [{label:'Cổng khách hàng Flask',path:'/customer'}] : []),
  ];
}
