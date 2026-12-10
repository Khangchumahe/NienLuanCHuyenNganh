import test from 'node:test';
import assert from 'node:assert/strict';
import {sandboxUrl,gatewayView,startGateway,reconcileGateway} from '../src/lib/gatewayApi.js';
test('sandbox URL rejects production and lookalike hosts',()=>{
 assert.equal(sandboxUrl('momo','https://test-payment.momo.vn/pay'),'https://test-payment.momo.vn/pay');
 for(const u of ['https://payment.momo.vn','https://test-payment.momo.vn.evil.test','https://test-payment.momo.vn@evil.test','javascript:alert(1)'])assert.equal(sandboxUrl('momo',u),null);
});
test('gateway data preserves provider-issued QR and rejects unknown status',()=>{
 const data={available:['momo'],gateway:{provider:'momo',state:'OPEN',amount:1000,pay_url:'https://test-payment.momo.vn/pay',qr_image:'data:image/svg+xml;base64,AAA='}};
 assert.equal(gatewayView(data).gateway.qr_image,data.gateway.qr_image);
 assert.throws(()=>gatewayView({...data,gateway:{...data.gateway,state:'PAID'}}));
});
test('start and reconcile send only provider or empty body with CSRF',async()=>{
 const calls=[];const fetcher=async(path,options)=>{calls.push({path,options});return {ok:true,json:async()=>({success:true})};};
 await startGateway(1,'momo','csrf',{fetcher});await reconcileGateway(1,'csrf',{fetcher});
 assert.deepEqual(JSON.parse(calls[0].options.body),{provider:'momo'});
 assert.deepEqual(JSON.parse(calls[1].options.body),{});
 assert.equal(calls[0].options.headers['X-CSRF-Token'],'csrf');
});

test('VNPay opens only the official PAY path and accepts a failed attempt', () => {
  const url = 'https://sandbox.vnpayment.vn/paymentv2/vpcpay.html?vnp_TxnRef=test';
  assert.equal(sandboxUrl('vnpay', url), url);
  for (const bad of [
    'https://sandbox.vnpayment.vn/other',
    'https://sandbox.vnpayment.vn.evil.test/paymentv2/vpcpay.html',
    'https://sandbox.vnpayment.vn/paymentv2/vpcpay.html#fragment',
  ]) assert.equal(sandboxUrl('vnpay', bad), null);
  const data = {available: ['vnpay'], gateway: {provider: 'vnpay', state: 'FAILED', amount: 5000}};
  assert.equal(gatewayView(data).gateway.state, 'FAILED');
});

test('VNPay retry identifies the failed attempt in a CSRF-protected request', async () => {
  const retryRef = 'abcdef1234567890abcdef12';
  const result = gatewayView({
    available: ['vnpay'], gateway: {provider: 'vnpay', state: 'FAILED', amount: 5000, retry_ref: retryRef}
  });
  assert.equal(result.gateway.retry_ref, retryRef);
  const fetcher = async (path, options) => {
    assert.equal(path, '/api/payment/gateway/1/start');
    assert.equal(options.headers['X-CSRF-Token'], 'csrf');
    assert.deepEqual(JSON.parse(options.body), {provider: 'vnpay', retry_ref: retryRef});
    return {ok: true, json: async () => ({success: true})};
  };
  await startGateway(1, 'vnpay', 'csrf', {retryRef, fetcher});
});
