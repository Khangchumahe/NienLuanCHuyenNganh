/** Bỏ dấu tiếng Việt + chữ thường, để tìm kiếm "ao khoac" vẫn ra "Áo khoác" */
export const norm = (s = '') =>
  String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');

/** Ngày dạng 07/12/2026 */
export const fmtDate = (d = new Date()) =>
  d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' });
