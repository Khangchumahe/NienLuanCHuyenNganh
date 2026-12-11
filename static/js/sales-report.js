class AuraSalesReport extends HTMLElement {
  connectedCallback() {
    const money = new Intl.NumberFormat('vi-VN', {style: 'currency', currency: 'VND'});
    const dateLabel = day => day.split('-').slice(1).reverse().join('/');
    const renderChart = (container, title, rows, field, format) => {
      const figure = document.createElement('figure');
      const caption = document.createElement('figcaption');
      caption.textContent = title;
      figure.append(caption);
      const chart = document.createElement('div');
      chart.className = 'sales-chart';
      const max = Math.max(1, ...rows.map(row => row[field]));
      for (const row of rows) {
        const bar = document.createElement('div');
        bar.className = 'sales-chart-day';
        const label = dateLabel(row.day) + ' · ' + format(row[field]);
        const value = document.createElement('span');
        value.title = label;
        value.setAttribute('role', 'img');
        value.setAttribute('aria-label', label);
        value.style.height = (100 * row[field] / max) + '%';
        const date = document.createElement('small');
        date.textContent = dateLabel(row.day);
        bar.append(value, date);
        chart.append(bar);
      }
      figure.append(chart);
      container.append(figure);
    };
    this.innerHTML = `
      <style>
        aura-sales .sales-charts { display:grid; gap:1.5rem; margin:1rem 0; }
        aura-sales figure { margin:0; min-width:0; }
        aura-sales figcaption { font-weight:600; margin-bottom:.5rem; }
        aura-sales .sales-chart { display:flex; gap:.5rem; padding:.5rem 0; overflow:auto; }
        aura-sales .sales-chart-day { flex:1 0 2.5rem; height:8rem; position:relative; padding-bottom:1.25rem; }
        aura-sales .sales-chart-day span { display:block; position:absolute; bottom:1.25rem; width:100%;
          max-width:3rem; min-height:2px; max-height:calc(100% - 1.25rem); background:#57534e; border-radius:3px; }
        aura-sales .sales-chart-day small { position:absolute; bottom:0; white-space:nowrap; }
      </style>
      <h2 class="display text-2xl">Số sản phẩm đã bán</h2>
      <form style="display:flex;flex-wrap:wrap;align-items:end;gap:12px;margin:12px 0">
        <label>Thời gian <select name="period" class="field">
          <option value="day">Hôm nay</option><option value="week" selected>Tuần này</option>
          <option value="month">Tháng này</option><option value="custom">Khoảng tùy chọn</option>
        </select></label>
        <label hidden>Từ ngày <input class="field" name="start" type="date" required disabled></label>
        <label hidden>Đến ngày <input class="field" name="end" type="date" required disabled></label>
        <button class="btn-outline" type="submit">Xem thống kê</button>
      </form>
      <p aria-live="polite"></p>
      <div class="sales-charts"></div>
      <small>Theo ngày tạo đơn (giờ Việt Nam), gồm đơn đã thanh toán, đang giao và đã giao.</small>`;
    const form = this.querySelector('form');
    const {period, start, end} = form.elements;
    const output = this.querySelector('p');
    const charts = this.querySelector('.sales-charts');
    const refresh = async () => {
      this.controller?.abort();
      const controller = new AbortController();
      this.controller = controller;
      const query = new URLSearchParams(new FormData(form));
      output.textContent = 'Đang tải…';
      charts.replaceChildren();
      try {
        const response = await fetch('/api/admin/dashboard/sales?' + query, {
          signal: controller.signal, cache: 'no-store'
        });
        const data = await response.json();
        if (!response.ok) throw Error(data.error || 'Không tải được thống kê.');
        const displayDate = day => day.split('-').reverse().join('/');
        output.textContent = displayDate(data.start) + ' – ' + displayDate(data.end) +
          ' · Đã bán ' + data.units.toLocaleString('vi-VN') + ' sản phẩm';
        renderChart(charts, 'Số lượng bán theo ngày', data.days, 'units', value => value.toLocaleString('vi-VN'));
        renderChart(charts, 'Doanh thu theo ngày', data.days, 'revenue', value => money.format(value));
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
      if (custom) {
        charts.replaceChildren();
        output.textContent = 'Chọn khoảng ngày rồi nhấn Xem thống kê.';
      }
      else refresh();
    };
    refresh();
  }
  disconnectedCallback() { this.controller?.abort(); }
}
customElements.define('aura-sales', AuraSalesReport);
