/**
 * Dữ liệu mẫu cho catalog. Khi có backend, chỉ cần thay các hàm ở cuối file
 * (getProduct / listProducts) bằng lời gọi API — các trang không cần sửa.
 *
 * `shape` chọn hình minh hoạ (xem components/garments.jsx).
 * Có ảnh thật thì thêm `image: '/img/ten.jpg'` (hoặc mảng `gallery`) → tự dùng ảnh thật,
 * ảnh lỗi/không tải được thì tự quay về hình minh hoạ.
 */

export const COLORS = {
  noir: { label: 'Đen', hex: '#171717', tint: '#d6d3d1' },
  ecru: { label: 'Kem', hex: '#c9bfa7', tint: '#ece7dc' },
  camel: { label: 'Nâu camel', hex: '#b48a5a', tint: '#e6d3b8' },
  olive: { label: 'Xanh olive', hex: '#6b6f45', tint: '#d9dbc2' },
  espresso: { label: 'Nâu espresso', hex: '#3b2a20', tint: '#dccdc2' },
  crimson: { label: 'Đỏ', hex: '#c0262d', tint: '#f1d4d4' },
};

/** Bảng màu "trung tính" dùng cho AI Palette Sync */
export const NEUTRALS = ['noir', 'ecru', 'camel', 'espresso'];

export const SIZES = [34, 36, 38, 40, 42, 44];

export const CATEGORIES = [
  { id: 'blazers', label: 'Áo blazer may đo' },
  { id: 'trousers', label: 'Quần ly xếp' },
  { id: 'cashmere', label: 'Vicuña & Cashmere' },
  { id: 'footwear', label: 'Giày Aura' },
  { id: 'bags', label: 'Túi da dáng cứng' },
  { id: 'evening', label: 'Áo khoác & Dạ tiệc' },
  { id: 'accessories', label: 'Phụ kiện Aura' },
];

export const CRAFTS = [
  { id: 'gots', label: 'Len nguyên chất đạt chuẩn GOTS' },
  { id: 'cashmere', label: 'Cashmere Mông Cổ thương mại công bằng' },
  { id: 'tuscan', label: 'Da bê Tuscan thuộc thực vật' },
];

export const OCCASIONS = [
  { id: 'salon', label: 'Salon Aura' },
  { id: 'travel', label: 'Du lịch đô thị' },
  { id: 'vernissage', label: 'Dạ hội Vernissage' },
];

export const PRICE_MIN = 7_500_000;
export const PRICE_MAX = 87_500_000;

const care = 'Chỉ giặt khô tại cửa hàng Aura được chứng nhận. Bảo quản trên móc gỗ tuyết tùng đi kèm, trong túi vải lanh.';

export const PRODUCTS = [
  {
    id: 'double-breasted-blazer',
    image: '/img/double-breasted-blazer.jpg',
    name: 'Áo blazer len cài hai hàng khuy dáng oversized',
    kind: 'May đo', material: 'Len nguyên chất', category: 'blazers', shape: 'blazer',
    price: 32000000, ai: 98, status: 'Sẵn tại cửa hàng', added: 9,
    colors: ['noir'], sizes: [34, 36, 38, 40, 42, 44],
    craft: ['gots'], occasions: ['salon', 'travel'],
    short: 'Đường vai kiến trúc cứng cáp cùng hàng khuy đôi điêu khắc.',
    description:
      'Một kiệt tác về tỷ lệ: đường vai kiến trúc cứng cáp, hàng khuy đôi sâu và phần ngực canvas làm thủ công giữ phom đẹp từ salon ra phố. Cắt rộng ở thân, hoàn thiện bằng đường may tay pick-stitch.',
    composition: '100% len twill nguyên chất đạt chuẩn GOTS, lót lụa cupro', care,
  },
  {
    id: 'pleated-silk-pant',
    image: '/img/pleated-silk-pant.jpg',
    name: 'Quần lụa ly xếp ống rộng',
    kind: 'Quần', material: 'Lụa dâu tằm', category: 'trousers', shape: 'pant',
    price: 22250000, ai: 95, status: 'Chỉ còn 4 sản phẩm', low: true, added: 7,
    colors: ['olive'], sizes: [34, 36, 38, 40, 42],
    craft: [], occasions: ['salon', 'vernissage'],
    short: 'Cạp cao, ly ngược và ống suông mềm chạm sàn.',
    description:
      'Cạp cao, ly ngược và ống rộng buông rủ như một tấm drape. May từ lụa crepe dâu tằm dày dặn, có đai grosgrain giấu bên trong giúp phom quần đứng dáng kiến trúc mà vẫn nhẹ nhàng.',
    composition: 'Lụa dâu tằm crepe dày, lót 100% lụa', care,
  },
  {
    id: 'sculpted-cashmere-turtleneck',
    image: '/img/sculpted-cashmere-turtleneck.jpg',
    name: 'Áo len cashmere cổ lọ dáng điêu khắc',
    kind: 'Đồ dệt kim', material: '100% Cashmere', category: 'cashmere', shape: 'knit',
    price: 19000000, ai: 99, status: 'Sẵn tại cửa hàng', added: 8,
    colors: ['ecru'], sizes: [34, 36, 38, 40, 42, 44],
    craft: ['cashmere'], occasions: ['travel', 'salon'],
    short: 'Cashmere nguyên chất Nội Mông 7-gauge dày dặn, cổ lọ tạo phom rõ nét.',
    description:
      'Cashmere nguyên chất Nội Mông 7-gauge dày dặn, dệt fully fashioned để cổ lọ tự đứng vững. Đặc, mềm và được làm ra để mặc suốt nhiều thập kỷ.',
    composition: '100% cashmere Mông Cổ thương mại công bằng (7-gauge)', care: 'Giặt tay nước lạnh hoặc hấp phục hồi tại bất kỳ cửa hàng Aura nào. Phơi phẳng.',
  },
  {
    id: 'minimalist-leather-tote',
    image: '/img/minimalist-leather-tote.jpg',
    name: 'Túi tote da tối giản dáng cứng',
    kind: 'Đồ da', material: 'May tay', category: 'bags', shape: 'tote',
    price: 36250000, ai: 91, status: 'Phiên bản giới hạn', added: 6, limited: true,
    colors: ['camel'], sizes: [],
    craft: ['tuscan'], occasions: ['travel', 'salon'],
    short: 'Da nguyên tấm thuộc thực vật, được một nghệ nhân may tay liền một lần.',
    description:
      'Da bê Tuscan nguyên tấm thuộc thực vật, cắt thành một khối kiến trúc duy nhất và do một nghệ nhân may tay liền mạch. Không lót, có số thứ tự, và sẽ lên màu patina chỉ thuộc về riêng bạn.',
    composition: 'Da bê Tuscan thuộc thực vật, phụ kiện đồng thau, chỉ lanh', care: 'Dưỡng da hai lần mỗi năm bằng sáp Aura. Tránh ẩm ướt kéo dài.',
  },
  {
    id: 'cocoon-wool-coat',
    image: '/img/cocoon-wool-coat.jpg',
    name: 'Áo khoác len hai mặt dáng cocoon',
    kind: 'Áo khoác', material: 'Hai mặt', category: 'evening', shape: 'coat',
    price: 34750000, ai: 96, status: 'Sẵn tại cửa hàng', added: 10,
    colors: ['camel'], sizes: [34, 36, 38, 40, 42, 44],
    craft: ['gots'], occasions: ['travel', 'vernissage'],
    short: 'Viền may hoàn thiện thủ công, vai rơi và phom cocoon ôm trọn.',
    description:
      'Len nguyên chất hai mặt với các đường viền hoàn thiện bằng tay, không lớp lót che giấu. Vai rơi và khối cocoon bao bọc cơ thể trong sự ấm áp điềm tĩnh, đậm chất kiến trúc.',
    composition: '100% len hai mặt nguyên chất đạt chuẩn GOTS', care,
  },
  {
    id: 'square-toe-ankle-boot',
    image: '/img/square-toe-ankle-boot.jpg',
    name: 'Bốt cổ ngắn mũi vuông chạm khắc',
    kind: 'Giày', material: 'Sản xuất tại Việt Nam', category: 'footwear', shape: 'boot',
    price: 17250000, ai: 94, status: 'Sẵn tại cửa hàng', added: 5,
    colors: ['camel'], sizes: [36, 37, 38, 39, 40, 41], sizesLabel: 'EU',
    craft: ['tuscan'], occasions: ['salon', 'travel'],
    short: 'Gót gỗ xếp lớp 50mm, đóng khuôn thủ công tại Việt Nam.',
    description:
      'Đóng khuôn thủ công tại Việt Nam, mũi vuông chạm khắc và gót gỗ xếp lớp 50mm. Đế Goodyear-welted có thể thay mới, đánh bóng sâu và trầm lặng.',
    composition: 'Thân da bê thuộc thực vật, lót da, gót gỗ xếp lớp thủ công', care: 'Đánh bóng bằng kem trung tính. Dịch vụ thay đế có tại mọi salon.',
  },
  {
    id: 'cashmere-fringe-scarf',
    image: '/img/cashmere-fringe-scarf.jpg',
    name: 'Khăn cashmere tua rua',
    kind: 'Phụ kiện', material: 'Viền thô', category: 'cashmere', shape: 'scarf',
    price: 8000000, ai: 93, status: 'Có sẵn tại Đồng Khởi', added: 4,
    colors: ['crimson'], sizes: [],
    craft: ['cashmere'], occasions: ['travel', 'salon'],
    short: '100% cashmere chải kỹ Mông Cổ với viền tua thắt nút thủ công.',
    description: 'Cashmere chải kỹ Mông Cổ, dệt khổ rộng và hoàn thiện bằng tua rua thắt nút thủ công. Cân bằng cổ áo khoác len bằng chiều sâu tông-sur-tông.',
    composition: '100% cashmere chải kỹ Mông Cổ thương mại công bằng', care: 'Giặt tay nước lạnh hoặc hấp phục hồi tại bất kỳ cửa hàng Aura nào.',
  },
  {
    id: 'sculpted-heel-boots',
    image: '/img/sculpted-heel-boots.jpg',
    name: 'Bốt da bê gót điêu khắc',
    kind: 'Giày', material: 'Đánh bóng thủ công', category: 'footwear', shape: 'boot',
    price: 17250000, ai: 92, status: 'Còn 1 đôi size FR 38', low: true, added: 3,
    colors: ['espresso'], sizes: [36, 37, 38, 39, 40, 41], sizesLabel: 'EU',
    craft: ['tuscan'], occasions: ['vernissage', 'salon'],
    short: 'Da bê espresso đánh bóng thủ công trên gót điêu khắc 65mm.',
    description: 'Gót điêu khắc 65mm bằng da bê espresso đánh bóng thủ công. Giữ vững một dáng người mềm mại bằng sự điềm đạm kiến trúc.',
    composition: 'Da bê Tuscan thuộc thực vật, đế da', care: 'Đánh bóng bằng kem trung tính.',
  },
  {
    id: 'brass-torc-collar',
    image: '/img/brass-torc-collar.jpg',
    name: 'Vòng cổ torc đồng thau đúc',
    kind: 'Phụ kiện', material: 'Đồng đúc sáp mất', category: 'accessories', shape: 'collar',
    price: 9500000, ai: 90, status: 'Phiên bản Aura', added: 2,
    colors: ['camel'], sizes: [],
    craft: [], occasions: ['vernissage', 'salon'],
    short: 'Vòng cổ điêu khắc đúc tay từ đồng sáp mất, bề mặt satin.',
    description: 'Điểm nhấn điêu khắc làm thủ công, đúc theo phương pháp sáp mất và hoàn thiện bằng ánh satin. Đặt vừa vặn nơi cổ áo khoác dạ may đo.',
    composition: 'Đồng đúc sáp mất, hoàn thiện satin', care: 'Lau bằng khăn khô.',
  },
  {
    id: 'cape-back-column',
    image: '/img/cape-back-column.jpg',
    name: 'Đầm cột điêu khắc lưng áo choàng',
    kind: 'Dạ tiệc', material: 'Barathéa Ý', category: 'evening', shape: 'column',
    price: 71250000, ai: 97, status: 'Look 18 • Nocturne', added: 11, limited: true,
    colors: ['noir'], sizes: [34, 36, 38, 40, 42],
    craft: ['gots'], occasions: ['vernissage'],
    short: 'Len barathéa Ý nguyên chất với lớp viền lụa faille ép.',
    description: 'Đường vai sắc lạnh cùng lưng áo choàng bằng len barathéa Ý nguyên chất, viền lụa faille ép. Khối cấu trúc sắc nét thay cho đồ trang trí.',
    composition: 'Len barathéa Ý nguyên chất, viền lụa faille ép', care,
  },
  {
    id: 'asymmetric-faille-sheath',
    image: '/img/asymmetric-faille-sheath.jpg',
    name: 'Đầm ôm faille bất đối xứng',
    kind: 'Dạ tiệc', material: 'Lụa crepe Pháp', category: 'evening', shape: 'sheath',
    price: 80000000, ai: 90, status: 'Look 07 • Alabaster', added: 12, limited: true,
    colors: ['noir'], sizes: [34, 36, 38, 40, 42],
    craft: [], occasions: ['vernissage'],
    short: 'Lụa crepe Pháp dày với khung vai giấu kín.',
    description: 'Lụa crepe Pháp dày cắt theo đường bất đối xứng, với khung vai giấu kín giữ nguyên phom dáng mà không lộ một đường may nào.',
    composition: 'Lụa crepe Pháp dày, khung xương giấu kín', care,
  },
  {
    id: 'olive-field-jacket',
    image: '/img/olive-field-jacket.jpg',
    name: 'Áo khoác field gabardine xanh olive',
    kind: 'Áo khoác', material: 'Gabardine cotton', category: 'evening', shape: 'field',
    price: 24500000, ai: 88, status: 'Sẵn tại cửa hàng', added: 1,
    colors: ['olive'], sizes: [36, 38, 40, 42, 44],
    craft: [], occasions: ['travel'],
    short: 'Gabardine Nhật dày dặn, cắt thành áo field jacket may đo.',
    description: 'Gabardine cotton Nhật dày dặn, cắt thành áo field jacket may đo với eo thắt và cúc sừng.',
    composition: '100% gabardine cotton Nhật, cúc sừng', care,
  },
];

/* ------------------------------------------------------------------ */
/* Truy xuất dữ liệu – nơi duy nhất cần đổi khi nối backend            */
/* ------------------------------------------------------------------ */
export const getProduct = (id) => PRODUCTS.find((p) => p.id === id);
export const listProducts = () => PRODUCTS;
export const categoryLabel = (id) => CATEGORIES.find((c) => c.id === id)?.label ?? id;

/** Sản phẩm sắp hết hàng → hiển thị chữ đỏ */
export const isLow = (p) => !!p.low;

/** Chuẩn hoá cỡ: giày dùng EU, còn lại dùng FR */
export const sizeLabel = (p, s) => (p.sizesLabel ? `EU ${s}` : `FR ${s}`);

export const LOOKS = [
  { id: 'look-18', no: 'LOOK 18', collection: 'Nocturne', title: 'Dáng cột Garnier', note: 'Khối lưng áo choàng, xương quai xanh để trống cho chiếc vòng kim loại sắc lạnh.', items: ['cape-back-column', 'brass-torc-collar', 'sculpted-heel-boots'] },
  { id: 'look-07', no: 'LOOK 07', collection: 'Alabaster', title: 'Faille chuyển động', note: 'Chiếc đầm ôm bất đối xứng lên hình như một tác phẩm điêu khắc.', items: ['asymmetric-faille-sheath', 'sculpted-heel-boots'] },
  { id: 'look-03', no: 'LOOK 03', collection: 'Solitude', title: 'Cô đơn kiến trúc', note: 'Blazer cài hai hàng khuy phối cùng lụa mềm như nước.', items: ['double-breasted-blazer', 'pleated-silk-pant', 'square-toe-ankle-boot'] },
  { id: 'look-11', no: 'LOOK 11', collection: 'Đô thị', title: 'Cocoon & Cashmere', note: 'Áo khoác cocoon phối lớp cùng áo cổ lọ điêu khắc.', items: ['cocoon-wool-coat', 'sculpted-cashmere-turtleneck', 'cashmere-fringe-scarf'] },
  { id: 'look-14', no: 'LOOK 14', collection: 'Du lịch', title: 'Hành trang Tuscan', note: 'Áo field jacket, cashmere và chiếc tote càng dùng càng đẹp.', items: ['olive-field-jacket', 'sculpted-cashmere-turtleneck', 'minimalist-leather-tote'] },
  { id: 'look-21', no: 'LOOK 21', collection: 'Vernissage', title: 'Đồng thau & Đen', note: 'Tailoring tông đen hoàn thiện bằng vòng cổ đồng đúc.', items: ['double-breasted-blazer', 'brass-torc-collar', 'square-toe-ankle-boot'] },
];
