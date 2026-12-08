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

test('mock accepts only exact loopback hosted checkout URL',()=>{
 const good='http://127.0.0.1:5001/pay/'+'a'.repeat(64);
 assert.equal(sandboxUrl('momo',good,'mock'),good);
 assert.equal(sandboxUrl('momo',good),null);
 for(const u of [good+'?x=1',good.replace('127.0.0.1','localhost'),good.replace('5001','5002'),good.replace('/pay/','/api/'),'https://test-payment.momo.vn/pay']){
   assert.equal(sandboxUrl('momo',u,'mock'),null);
 }
 assert.equal(gatewayView({available:['momo'],mode:'mock',gateway:{mode:'mock',provider:'momo',state:'OPEN',amount:1000,pay_url:good}}).gateway.pay_url,good);
});
