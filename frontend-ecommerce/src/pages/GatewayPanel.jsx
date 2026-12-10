import {useEffect, useRef, useState} from 'react';
import {readGateway, startGateway, reconcileGateway, sandboxUrl} from '../lib/gatewayApi';
import {formatVnd} from '../lib/catalogApi';

const setupFallback = 'Flask chưa bật VNPay Sandbox. Kiểm tra .env, khởi động lại Flask rồi tải lại trạng thái.';

export default function GatewayPanel({order, csrfToken, authBusy, onBusy, onReload, onResult}) {
  const id = order.id;
  const [state, setState] = useState(null);
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    readGateway(id, {signal: controller.signal})
      .then(data => { if (active) setState({revision, data}); })
      .catch(error => { if (active) setState({revision, error: error.message}); });
    return () => { active = false; controller.abort(); };
  }, [id, revision]);

  const current = state?.revision === revision ? state : null;
  const gateway = current?.data?.gateway;
  const vnpayReady = current?.data?.available.includes('vnpay');
  const disabled = busy || authBusy || !csrfToken;
  const retryRef = gateway?.retry_ref;
  const canStart = vnpayReady && (!gateway || retryRef);
  const payUrl = gateway?.provider === 'vnpay' && gateway.state === 'OPEN'
    ? sandboxUrl('vnpay', gateway.pay_url) : null;

  async function run(start) {
    if (disabled || lock.current || (start && !canStart)) return;
    lock.current = true;
    setBusy(true);
    onBusy(true);
    try {
      if (start) {
        const {gateway: attempt} = await startGateway(id, 'vnpay', csrfToken, {retryRef});
        const url = attempt?.provider === 'vnpay' && attempt.state === 'OPEN'
          ? sandboxUrl('vnpay', attempt.pay_url) : null;
        if (url) window.location.assign(url);
        else onResult('Chưa mở được trang VNPay. Hãy tải lại trạng thái đơn.');
      } else {
        const result = await reconcileGateway(id, csrfToken);
        if (result.verified) onResult('Thanh toán thành công.');
        else if (result.failed) onResult('VNPay đã xác nhận giao dịch thất bại. Bạn có thể thử thanh toán lại.');
        else onResult('VNPay chưa xác nhận kết quả cuối cùng. Hãy kiểm tra lại sau.');
      }
    } catch (error) {
      onResult(error.message);
    } finally {
      lock.current = false;
      setBusy(false);
      onBusy(false);
      onReload();
    }
  }

  return <section className="card mt-6 p-5 sm:p-6" aria-label="VNPay Sandbox">
    <h2 className="display text-2xl">VNPay Sandbox</h2>
    {gateway ? <>
      {gateway.provider === 'vnpay'
        ? <p className="mt-3 text-sm">{formatVnd(gateway.amount)} · Trạng thái giao dịch: {gateway.state}</p>
        : <p className="mt-3 text-sm">Đơn đang có một giao dịch trước đó. Kiểm tra kết quả để cập nhật trạng thái đơn.</p>}
      {gateway.provider === 'vnpay' && !vnpayReady && <p role="status" className="mt-3 text-sm">{current.data.vnpay_setup_error ?? setupFallback}</p>}
      {gateway.provider === 'vnpay' && gateway.state === 'UNKNOWN' &&
        <p className="mt-3 text-sm">Liên kết có thể đã hết hạn. Hãy kiểm tra kết quả giao dịch cũ trước khi thanh toán lại.</p>}
      {retryRef && <button type="button" className="btn-primary mt-4" disabled={disabled || !vnpayReady}
        onClick={() => run(true)}>Thử lại VNPay</button>}
      {payUrl && <a className="btn-primary mt-4 inline-flex" href={payUrl} rel="noreferrer">Tiếp tục thanh toán VNPay Sandbox</a>}
      {['CREATING', 'OPEN', 'UNKNOWN'].includes(gateway.state) && <button type="button" className="btn-outline mt-3" disabled={disabled} onClick={() => run(false)}>Kiểm tra kết quả sandbox</button>}
    </> : <>
      <button type="button" className="btn-primary mt-4" disabled={disabled || !vnpayReady} onClick={() => run(true)}>Thanh toán VNPay Sandbox</button>
      {!current && <p role="status" className="mt-3 text-sm">Đang kiểm tra cấu hình VNPay…</p>}
      {current?.error && <p role="alert" className="mt-3 text-sm text-red-800">{current.error}</p>}
      {current?.data && !vnpayReady && <p role="status" className="mt-3 text-sm">{current.data.vnpay_setup_error ?? setupFallback}</p>}
    </>}
    <button className="btn-outline mt-3" type="button" disabled={disabled} onClick={() => setRevision(n => n + 1)}>Tải lại trạng thái VNPay</button>
  </section>;
}
