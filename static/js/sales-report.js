class AuraSalesReport extends HTMLElement {
  connectedCallback() {
    this.innerHTML = `
      <h2 class="display text-2xl">Số sản phẩm đã bán</h2>
      <form style="display:flex;flex-wrap:wrap;align-items:end;gap:12px;margin:12px 0">
        <label>Thời gian <select name="period" class="field">
          <option value="day">Hôm nay</option><option value="week">Tuần này</option>
          <option value="month">Tháng này</option><option value="custom">Khoảng tùy chọn</option>
        </select></label>
        <label hidden>Từ ngày <input class="field" name="start" type="date" required disabled></label>
        <label hidden>Đến ngày <input class="field" name="end" type="date" required disabled></label>
        <button class="btn-outline" type="submit">Xem thống kê</button>
      </form>
      <p aria-live="polite"></p>
      <small>Theo ngày tạo đơn (giờ Việt Nam), gồm đơn đã thanh toán, đang giao và đã giao.</small>`;
    const form = this.querySelector('form');
    const {period, start, end} = form.elements;
    const output = this.querySelector('p');
    const refresh = async () => {
      this.controller?.abort();
      const controller = new AbortController();
      this.controller = controller;
      const query = new URLSearchParams(new FormData(form));
      output.textContent = 'Đang tải…';
      try {
        const response = await fetch('/api/admin/dashboard/sales?' + query, {
          signal: controller.signal, cache: 'no-store'
        });
        const data = await response.json();
        if (!response.ok) throw Error(data.error || 'Không tải được thống kê.');
        const displayDate = day => day.split('-').reverse().join('/');
        output.textContent = displayDate(data.start) + ' – ' + displayDate(data.end) +
          ' · Đã bán ' + data.units.toLocaleString('vi-VN') + ' sản phẩm';
      } catch (error) {
        if (!controller.signal.aborted) output.textContent = error.message;
      }
    };
    form.onsubmit = event => { event.preventDefault(); refresh(); };
    form.oninput = () => {
      this.controller?.abort();
      const custom = period.value === 'custom';
      for (const field of [start, end]) {
        field.parentElement.hidden = !custom;
        field.disabled = !custom;
      }
      end.min = start.value;
      if (custom) output.textContent = 'Chọn khoảng ngày rồi nhấn Xem thống kê.';
      else refresh();
    };
    refresh();
  }
  disconnectedCallback() { this.controller?.abort(); }
}
customElements.define('aura-sales', AuraSalesReport);
