import {useEffect, useRef, useState} from 'react';
import {readGateway, startGateway, reconcileGateway, sandboxUrl} from '../lib/gatewayApi';
import {formatVnd} from '../lib/catalogApi';
import {cancelPending} from '../lib/paymentApi';

const autoCheckInterval = 20000;
const autoCheckLimit = 10;
const setupFallback = 'Flask chưa bật VNPay Sandbox. Kiểm tra .env, khởi động lại Flask rồi tải lại trạng thái.';

export default function GatewayPanel({order, returningFromVNPay, csrfToken, authBusy, onBusy, onReload, onResult}) {
  const id = order.id;
  const [state, setState] = useState(null);
  const [checkError, setCheckError] = useState('');
  const [busy, setBusy] = useState(false);
  const [checking, setChecking] = useState(false);
  const lock = useRef(false);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    readGateway(id, {signal: controller.signal})
      .then(data => { if (active) setState({data}); })
      .catch(error => { if (active) setState({error: error.message}); });
    return () => { active = false; controller.abort(); };
  }, [id, returningFromVNPay]);

  const current = state;
  const gateway = current?.data?.gateway;
  const vnpayReady = current?.data?.available.includes('vnpay');
  const local = current?.data?.vnpay_local === true;
  const disabled = busy || checking || authBusy || !csrfToken;
  const retryRef = gateway?.retry_ref;
  const canStart = vnpayReady && (!gateway || retryRef);
  const payUrl = gateway?.provider === 'vnpay' && gateway.state === 'OPEN'
    ? sandboxUrl('vnpay', gateway.pay_url) : null;

  const autoCheck = (local || returningFromVNPay) && order.status === 'PENDING_PAYMENT' && gateway?.provider === 'vnpay' &&
    ['OPEN', 'UNKNOWN'].includes(gateway.state) && Boolean(csrfToken);

  useEffect(() => {
    if (!autoCheck) return;
    const controller = new AbortController();
    let attempts = 0;
    let lastStarted = 0;
    let finished = false;

    async function check() {
      if (controller.signal.aborted || finished || document.hidden || lock.current ||
          attempts >= autoCheckLimit || Date.now() - lastStarted < autoCheckInterval) return;
      lock.current = true;
      lastStarted = Date.now();
      attempts += 1;
      setChecking(true);
      try {
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(40000)]);
        const result = await reconcileGateway(id, csrfToken, {signal});
        if (controller.signal.aborted) return;
        setCheckError('');
        if (result.verified || result.failed) {
          finished = true;
          onResult(result.verified ? 'Thanh toán thành công.' :
            'VNPay đã xác nhận giao dịch thất bại. Bạn có thể thử thanh toán lại.');
          onReload();
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          setCheckError(error.message);
          if ([401, 403].includes(error.status)) finished = true;
        }
      } finally {
        lock.current = false;
        if (!controller.signal.aborted) setChecking(false);
      }
    }

    const initial = window.setTimeout(check, 800);
    const timer = window.setInterval(check, autoCheckInterval);
    window.addEventListener('focus', check);
    document.addEventListener('visibilitychange', check);
    return () => {
      controller.abort();
      setChecking(false);
      window.clearTimeout(initial);
      window.clearInterval(timer);
      window.removeEventListener('focus', check);
      document.removeEventListener('visibilitychange', check);
    };
  }, [autoCheck, csrfToken, id, onReload, onResult]);

  const canCancel = order.status === 'PENDING_PAYMENT' && gateway?.provider === 'vnpay';
  async function run(action) {
    const start = action === 'start';
    if (disabled || lock.current || (start && !canStart)) return;
    if (action === 'cancel' && (!canCancel || !window.confirm('Hủy đơn hàng này? AURA sẽ kiểm tra trạng thái trên VNPay trước.'))) return;
    const paymentTab = start && local ? window.open('about:blank', '_blank') : null;
    if (paymentTab) paymentTab.opener = null;
    lock.current = true;
    setBusy(true);
    onBusy(true);
    let reload = action !== "reconcile";
    try {
      if (action === 'cancel') {
        await cancelPending({order}, csrfToken, {signal: AbortSignal.timeout(45000)});
        onResult('Đơn đã hủy và hàng đã được hoàn vào kho.');
      } else if (start) {
        const {gateway: attempt} = await startGateway(id, 'vnpay', csrfToken, {retryRef});
        const url = attempt?.provider === 'vnpay' && attempt.state === 'OPEN'
          ? sandboxUrl('vnpay', attempt.pay_url) : null;
        if (url) {
          if (paymentTab && !paymentTab.closed) paymentTab.location.replace(url);
          else window.location.assign(url);
        } else {
          paymentTab?.close();
          onResult('Chưa mở được trang VNPay. Hãy tải lại trạng thái đơn.');
        }
      } else {
        const result = await reconcileGateway(id, csrfToken);
        setCheckError('');
        reload = result.verified || result.failed;
        if (result.verified) onResult('Thanh toán thành công.');
        else if (result.failed) onResult('VNPay đã xác nhận giao dịch thất bại. Bạn có thể thử thanh toán lại.');
        else onResult('VNPay chưa xác nhận kết quả cuối cùng. Hãy kiểm tra lại sau.');
      }
    } catch (error) {
      paymentTab?.close();
      if (action === "reconcile") setCheckError(error.message);
      else onResult(error.message);
    } finally {
      lock.current = false;
      setBusy(false);
      onBusy(false);
      if (reload) onReload();
    }
  }

  return <section className="card mt-6 p-5 sm:p-6" aria-label="VNPay Sandbox">
    <h2 className="display text-2xl">VNPay Sandbox</h2>
    {local && <p className="mt-3 text-sm">AURA tự đối soát khi trang đơn đang mở. Nếu VNPay không quay về, hãy mở lại tab AURA.</p>}
    {checking && <p role="status" className="mt-3 text-sm">Đang xác nhận thanh toán với VNPay…</p>}
    {checkError && <p role="alert" className="mt-3 text-sm text-red-800">{checkError}</p>}
    {gateway ? <>
      {gateway.provider === 'vnpay'
        ? <p className="mt-3 text-sm">{formatVnd(gateway.amount)} · {gateway.state === 'FAILED' ? 'Thanh toán thất bại' : 'Chờ xác nhận từ VNPay'}</p>
        : <p className="mt-3 text-sm">Đơn đang có một giao dịch trước đó. Kiểm tra kết quả để cập nhật trạng thái đơn.</p>}
      {gateway.provider === 'vnpay' && !vnpayReady && <p role="status" className="mt-3 text-sm">{current.data.vnpay_setup_error ?? setupFallback}</p>}
      {retryRef && <button type="button" className="btn-primary mt-4" disabled={disabled || !vnpayReady}
        onClick={() => run("start")}>Thử lại VNPay</button>}
      {['CREATING', 'OPEN', 'UNKNOWN'].includes(gateway.state) && <button type="button" className="btn-outline mt-3" disabled={disabled} onClick={() => run("reconcile")}>Kiểm tra thanh toán</button>}
      {payUrl && !returningFromVNPay && !checking && !checkError &&
        <a className="mt-3 ml-3 inline-flex text-sm underline" href={payUrl}
          target={local ? "_blank" : undefined} rel="noopener noreferrer">Mở lại trang VNPay</a>}
    </> : <>
      <button type="button" className="btn-primary mt-4" disabled={disabled || !vnpayReady} onClick={() => run("start")}>Thanh toán VNPay Sandbox</button>
      {!current && <p role="status" className="mt-3 text-sm">Đang kiểm tra cấu hình VNPay…</p>}
      {current?.error && <p role="alert" className="mt-3 text-sm text-red-800">{current.error}</p>}
      {current?.data && !vnpayReady && <p role="status" className="mt-3 text-sm">{current.data.vnpay_setup_error ?? setupFallback}</p>}
    </>}
    {canCancel && <div className="mt-4 border-t border-stone-200 pt-4">
      <button type="button" className="btn-outline" disabled={disabled} onClick={() => run("cancel")}>Hủy đơn</button>
    </div>}
  </section>;
}
