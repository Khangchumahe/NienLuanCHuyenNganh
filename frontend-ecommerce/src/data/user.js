import { fmtDate } from '../lib/text';

/** Hạng thành viên – nội dung lấy từ trang Account (Figma) */
export const TIERS = [
  {
    id: 1, no: 'HẠNG I', name: 'Đặc Quyền', range: '0 - 4.999 ĐIỂM', min: 0, max: 4999, rate: 0.05,
    tagline: 'Nền tảng của thời trang cao cấp may sẵn',
    perks: ['Xem trước lookbook số theo mùa', 'Quyền vào salon riêng tiêu chuẩn', 'Lời chúc kỷ niệm của Aura hằng năm'],
  },
  {
    id: 2, no: 'HẠNG II', name: 'Tinh Tú', range: '5.000 - 9.999 ĐIỂM', min: 5000, max: 9999, rate: 0.1,
    tagline: 'Bước vào các salon riêng',
    perks: ['Toàn bộ quyền lợi hạng Đặc Quyền', 'Giao hàng nhanh toàn quốc miễn phí', 'Đặt trước phòng thử đồ riêng'],
  },
  {
    id: 3, no: 'HẠNG III', name: 'Nocturne Tinh Hoa', range: '10.000 - 19.999 ĐIỂM', min: 10000, max: 19999, rate: 0.15,
    tagline: 'Tinh hoa Couture & lưu trữ',
    perks: [
      'Stylist riêng (Elena AI & quản gia Gia Bảo T.)',
      'Chỉnh sửa may đo & thêu monogram miễn phí',
      'Thư mời trình diễn tại Tuần lễ Thời trang Quốc tế Việt Nam',
      'Ưu tiên danh sách chờ các đợt capsule giới hạn',
    ],
  },
  {
    id: 4, no: 'HẠNG IV', name: 'Salon Lưu Trữ', range: '20.000+ ĐIỂM', min: 20000, max: Infinity, rate: 0.2,
    tagline: 'Đẳng cấp bảo trợ cao nhất',
    perks: [
      'Ưu tiên xem trước sàn diễn & đặt hàng trước',
      'Thợ may đến tận nơi bàn giao & giao hàng tận tay toàn quốc',
      'Quà tặng theo mùa may đo riêng từ ban giám đốc sáng tạo',
    ],
  },
];

export const tierFor = (pts) => [...TIERS].reverse().find((t) => pts >= t.min) ?? TIERS[0];
export const nextTier = (pts) => TIERS.find((t) => t.min > pts) ?? null;

export const REWARDS = [
  { id: 'r-pocket', name: 'Khăn cài túi lụa twill', cost: 1500, desc: 'Viền cuộn tay, in tại TP. Hồ Chí Minh.' },
  { id: 'r-care', name: 'Bộ chăm sóc trang phục gỗ tuyết tùng', cost: 2500, desc: 'Móc gỗ tuyết tùng, túi vải lanh và phiếu hấp phục hồi.' },
  { id: 'r-fitting', name: 'Buổi thử đồ riêng', cost: 3000, desc: 'Một giờ cùng thợ may bậc thầy, tại nhà bạn hoặc tại Aura Đồng Khởi.' },
  { id: 'r-monogram', name: 'Dịch vụ thêu monogram', cost: 4000, desc: 'Thêu tay chữ cái đầu tên lên bất kỳ trang phục nào của bạn.' },
  { id: 'r-credit', name: 'Tín dụng Aura 2.500.000₫', cost: 10000, desc: 'Áp dụng khi thanh toán trên aurafashion.vn hoặc tại mọi salon.' },
  { id: 'r-runway', name: 'Thư mời hàng ghế đầu sàn diễn', cost: 15000, desc: 'Hai chỗ ngồi tại buổi trình diễn tại Việt Nam kế tiếp, kèm tiệc salon sau show.' },
];

export const DEMO_EMAIL = 'minhanh.nguyen@aurafashion.vn';

export const DEMO_USER = {
  honorific: 'Chị',
  name: 'Nguyễn Minh Anh',
  moniker: 'Minh Anh',
  email: DEMO_EMAIL,
  phone: '0901 234 567',
  birth: '1992-10-14',
  pronouns: 'Cô ấy / Bà ấy',
  memberSince: 2021,
  clientNo: 'AUR-9042-VN',
  points: 14850,
  communication: 'Nhắn tin trực tiếp với quản gia & Email riêng',
  language: 'Tiếng Việt (Ngôn ngữ chính)',
  emergency: { name: 'Trần Quốc Khánh', role: 'Đại diện salon được ủy quyền & người hộ tống', phone: '0912 345 678' },
  addresses: [
    { id: 'a1', label: 'Nhà riêng tại TP. Hồ Chí Minh', line: '25 Nguyễn Huệ, Phường Bến Nghé, Quận 1', city: 'TP. Hồ Chí Minh, Việt Nam', isDefault: true },
    { id: 'a2', label: 'Căn hộ tại Hà Nội', line: '18 Phan Chu Trinh, Phường Phan Chu Trinh, Quận Hoàn Kiếm', city: 'Hà Nội, Việt Nam', isDefault: false },
  ],
  measurements: { unit: 'cm', height: 178, bust: 92, waist: 68, hips: 96, shoulder: 42, sleeve: 61, inseam: 81, fit: 'Dáng kiến trúc' },
  prefs: { newsletter: true, sms: false, runwayInvites: true, aiMemory: true },
  twoFactor: true,
  passkeys: [
    { id: 'pk1', name: 'MacBook Pro • Touch ID', added: '12/03/2025' },
    { id: 'pk2', name: 'iPhone 15 • Face ID', added: '02/06/2025' },
  ],
  redeemed: [],
  ledger: [
    { id: 'l1', date: '18/11/2025', label: 'Mua hàng AUR-849204 — Blazer len & Quần lụa', pts: 2170 },
    { id: 'l2', date: '14/10/2025', label: 'Điểm đặc quyền sinh nhật', pts: 500 },
    { id: 'l3', date: '02/10/2025', label: 'Mua hàng AUR-771203 — Capsule Cashmere', pts: 1240 },
    { id: 'l4', date: '21/08/2025', label: 'Đã đổi — Khăn cài túi lụa twill', pts: -1500 },
    { id: 'l5', date: '09/06/2025', label: 'Mua hàng AUR-690118 — Túi tote da Tuscan', pts: 1450 },
    { id: 'l6', date: '15/03/2025', label: 'Điểm thưởng lịch hẹn salon riêng', pts: 300 },
  ],
};

/** Tạo hồ sơ mới khi đăng ký */
export function newUser({ name, email }) {
  const clean = (name || email.split('@')[0] || 'Khách').trim();
  const first = clean.split(/\s+/)[0];
  return {
    ...DEMO_USER,
    honorific: '',
    name: clean,
    moniker: first,
    email,
    phone: '',
    birth: '',
    pronouns: '',
    memberSince: new Date().getFullYear(),
    clientNo: `AUR-${Math.floor(1000 + Math.random() * 9000)}-VN`,
    points: 500,
    emergency: { name: '', role: '', phone: '' },
    addresses: [],
    measurements: { unit: 'cm', height: '', bust: '', waist: '', hips: '', shoulder: '', sleeve: '', inseam: '', fit: 'Vừa vặn may đo' },
    passkeys: [],
    twoFactor: false,
    redeemed: [],
    ledger: [{ id: 'l0', date: fmtDate(), label: 'Chào mừng đến với AURA FASHION', pts: 500 }],
  };
}

/** Nhãn số đo (dùng ở trang Tài khoản và Hồ sơ) */
export const MEASURE_LABELS = {
  height: 'Chiều cao', bust: 'Vòng ngực', waist: 'Vòng eo', hips: 'Vòng mông',
  shoulder: 'Ngang vai', sleeve: 'Dài tay', inseam: 'Dài trong chân',
};
