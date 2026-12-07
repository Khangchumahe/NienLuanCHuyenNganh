import { useEffect, useRef, useState } from 'react';
import { Plus, Send, Sparkles } from 'lucide-react';
import { Link, navigate } from '../lib/router';
import { isProductId } from '../lib/catalogApi';

const PROMPTS = [
  'SKU DEMO-AO-NAM-01-S: còn tồn kho không?',
  'Chính sách đổi trả thế nào?',
  'Áo Sơ Mi Nam Oxford Đen: cao 1m68 nặng 63kg nên mặc size nào?',
  'Phối đồ với Áo Sơ Mi Nam Oxford Đen',
];
const GREETING = { role: 'assistant', content: 'Xin chào! Mình là Stylist AURA. Hãy hỏi về sản phẩm, size, tồn kho hoặc chính sách cửa hàng.' };
const currency = new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' });

function Product({ product }) {
  const img = typeof product.image_url === 'string' && product.image_url.startsWith('/static/') && !product.image_url.includes('\\') ? product.image_url : null;
  return <article className="overflow-hidden rounded-xl bg-stone-50 ring-1 ring-stone-200/70">
    {img && <img src={img} alt={product.name} className="h-40 w-full object-contain" loading="lazy" />}
    <div className="p-4">
      <p className="eyebrow !text-[10px]">Dữ liệu backend · ID {product.id}</p>
      <p className="display mt-1 text-lg">{product.name}</p>
      {typeof product.price === 'number' && Number.isFinite(product.price) && <p className="mt-1 text-sm">{currency.format(product.price)}</p>}
      {product.material && <p className="mt-1 text-xs text-zinc-700">{product.material}</p>}
      {Array.isArray(product.available_colors) && product.available_colors.length > 0 && <p className="mt-1 text-xs">Màu: {product.available_colors.join(', ')}</p>}
      <p className="mt-2 text-[11px] text-stone-500">{isProductId(product.id) && <Link to={`/product/${product.id}`} className="link-underline">Xem chi tiết sản phẩm</Link>} · Chọn biến thể tại trang chi tiết để thêm vào giỏ.</p>
    </div>
  </article>;
}

function responseLabel(data) {
  const trace = data.rag_trace || {};
  if (trace.generation_mode === 'verified_template') return 'Mẫu trả lời kiểm chứng';
  if (trace.gemini?.status === 'skipped_clarification' || trace.intent === 'CLARIFY') return 'Hỏi lại thông tin';
  if (trace.gemini?.status === 'error' || trace.gemini?.status === 'circuit_open') return 'Dự phòng backend';
  if (data.mode === 'disabled') return 'Chatbot tạm tắt';
  if (data.mode === 'llm' && !data.degraded) return data.cache_hit ? 'LLM · cache' : 'LLM';
  return 'Backend rules / template';
}

export default function ChatbotWidget({ query }) {
  const productId = isProductId(query?.product_id) ? Number(query.product_id) : null;
  const [msgs, setMsgs] = useState([GREETING]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState('');
  const lock = useRef(false);
  const controllerRef = useRef(null);
  const end = useRef(null);
  useEffect(() => { if (typeof query?.q === 'string') setInput(query.q.slice(0, 500)); }, [query?.q]);
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }); }, [msgs, busy, failure]);
  useEffect(() => () => controllerRef.current?.abort(), []);

  async function send(value) {
    const message = value.trim();
    if (!message || lock.current) return;
    if (message.length > 500) { setFailure('Tin nhắn tối đa 500 ký tự.'); return; }
    lock.current = true;
    setBusy(true); setFailure(''); setInput('');
    const history = msgs.filter(m => m !== GREETING && !m.failed).slice(-10).map(({ role, content }) => ({ role, content }));
    setMsgs(old => [...old, { role: 'user', content: message }]);
    const controller = new AbortController(); controllerRef.current = controller;
    const timeout = window.setTimeout(() => controller.abort(), 90000);
    try {
      const res = await fetch('/api/ai/chat', {
        method: 'POST', credentials: 'same-origin', signal: controller.signal,
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ message, conversation_history: history, ...(productId ? {product_id:productId} : {}) }),
      });
      let payload;
      try { payload = await res.json(); } catch { throw new Error('Backend không trả JSON hợp lệ. Hãy kiểm tra Flask đang chạy.'); }
      if (!res.ok || !payload.success) throw new Error(payload.error || `Backend HTTP ${res.status}`);
      const data = payload.data;
      if (typeof data?.answer !== 'string' || !data.answer.trim()) throw new Error('Backend chưa trả nội dung câu trả lời.');
      const products = Array.isArray(data.recommended_products) ? data.recommended_products.filter(p => p && typeof p.name === 'string').slice(0, 3) : [];
      setMsgs(old => [...old, { role: 'assistant', content: data.answer, products, source: responseLabel(data) }]);
    } catch (error) {
      setFailure(error.name === 'AbortError' ? 'Yêu cầu bị hủy hoặc quá 90 giây. Kiểm tra backend trước khi gửi lại.' : error.message || 'Không kết nối được Flask.');
      setMsgs(old => old.map((m, i) => i === old.length - 1 && m.role === 'user' ? { ...m, failed: true } : m));
      setInput(message);
    } finally {
      window.clearTimeout(timeout); controllerRef.current = null; lock.current = false; setBusy(false);
    }
  }

  return <div className="shell py-6">
    <div className="card grid min-h-[35rem] grid-cols-[minmax(0,1fr)] overflow-hidden md:grid-cols-[17rem_minmax(0,1fr)]">
      <aside className="border-r border-stone-100 bg-stone-50/70 p-5">
        <button type="button" disabled={busy} onClick={() => { setMsgs([GREETING]); setFailure(''); setInput(''); if(productId) navigate('/stylist'); }} className="btn-primary w-full"><Plus className="size-4" /> Cuộc tư vấn mới</button>
        <p className="eyebrow mt-7">Tích hợp thử nghiệm</p>
        <p className="mt-2 text-sm leading-6 text-stone-700">Tin nhắn gửi tới Flask, không dùng reply mẫu hoặc điểm AI giả. Quyền truy cập đơn hàng do session Flask quyết định; giao diện không tự gửi user ID.</p>
        <p className="mt-4 text-xs text-stone-600">Catalog, chi tiết và đăng nhập dùng Flask. Giỏ hàng theo biến thể thật; checkout và thanh toán chưa tích hợp.</p>
      </aside>
      <section className="flex min-w-0 flex-col">
        <header className="border-b border-stone-100 px-6 py-4">
          <p className="flex items-center gap-2 font-semibold"><Sparkles className="size-4" /> AURA Stylist</p>
          <p className="mt-1 text-xs text-stone-600">API /api/ai/chat · SQLite / Gemini tùy cấu hình backend</p>
          {productId && <p className="mt-2 text-xs">Đang tư vấn sản phẩm ID {productId} · <Link to={`/product/${productId}`} className="link-underline">Xem chi tiết</Link></p>}
        </header>
        <div className="max-h-[57vh] min-h-[21rem] flex-1 space-y-5 overflow-y-auto bg-stone-50/40 p-6" aria-live="polite">
          {msgs.map((m, i) => <div key={i} className={m.role === 'user' ? 'ml-auto max-w-xl rounded-2xl bg-stone-900 px-5 py-4 text-stone-50' : 'mr-auto max-w-2xl rounded-2xl bg-white px-5 py-4 shadow-soft'}>
            <p className="whitespace-pre-wrap break-words text-sm leading-6">{m.content}</p>
            {m.failed && <p className="mt-1 text-xs">Chưa nhận phản hồi thành công</p>}
            {m.source && <p className="mt-2 text-xs text-stone-500">{m.source}</p>}
            {m.products?.length > 0 && <div className="mt-4 grid gap-3 sm:grid-cols-2">{m.products.map((p, j) => <Product key={`${p.id}-${j}`} product={p} />)}</div>}
          </div>)}
          {busy && <p className="text-sm text-stone-500" role="status">Đang truy vấn backend…</p>}
          {failure && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-800" role="alert">{failure}</p>}
          <div ref={end} />
        </div>
        <footer className="border-t border-stone-100 p-5">
          <div className="mb-3 flex flex-wrap gap-2">{PROMPTS.map(p => <button key={p} type="button" disabled={busy} onClick={() => send(p)} className="rounded-full bg-stone-100 px-3 py-1.5 text-xs text-stone-700 disabled:opacity-50">{p}</button>)}</div>
          <form onSubmit={e => { e.preventDefault(); send(input); }} className="relative">
            <input value={input} onChange={e => setInput(e.target.value)} maxLength={500} disabled={busy} aria-label="Tin nhắn" placeholder="Hỏi về sản phẩm trong cửa hàng…" className="field !py-3.5 pr-14" />
            <button type="submit" disabled={busy || !input.trim()} className="absolute right-1.5 top-1.5 flex size-10 items-center justify-center rounded-lg bg-stone-900 text-stone-50 disabled:opacity-50" aria-label="Gửi"><Send className="size-4" /></button>
          </form>
        </footer>
      </section>
    </div>
  </div>;
}
