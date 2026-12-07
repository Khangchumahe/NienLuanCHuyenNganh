import test from 'node:test';
import assert from 'node:assert/strict';
import {pendingPayment,normalizeSamples,readSamples,paymentBody,paySample,cancelPending} from '../src/lib/paymentApi.js';
import {readOrder} from '../src/lib/checkoutApi.js';
const data={order:{id:5,order_code:'ORD-123456789A',status:'PENDING_PAYMENT',total_amount:379000},payment:{transaction_code:'TRX-ABCDEF1234',status:'PENDING',amount:379000},items:[],history:[]};
const raw={cards:[{id:'credit-test',category:'CREDIT',brand:'Test',card_number:'test-card',expiry_date:'12/30',cvv:'000',otp:'111111'},{id:'atm-test',category:'ATM',brand:'Test ATM',card_number:'test-atm',expiry_date:'12/30',cvv:'',otp:'123456'}],wallets:[{id:'wallet-test',name:'Test Wallet',phone:'sample-phone',otp:'111111'}]};
const samples=normalizeSamples(raw);
const mock=(body,status=200)=>{const calls=[];return {calls,fetcher:async(path,options)=>{calls.push({path,options});return {ok:status>=200&&status<300,status,json:async()=>body};}}};
test('only owner pending reference with matching amount permits payment',()=>{assert.equal(pendingPayment(data).orderId,5);for(const d of [{...data,payment:null},{...data,payment:{...data.payment,amount:1}},{...data,payment:{...data.payment,status:'SUCCESS'}},{...data,order:{...data.order,status:'PAID'}}])assert.equal(pendingPayment(d),null);});
test('read order preserves server payment metadata without inventing old contract',async()=>{const r=await readOrder(5,mock({success:true,data}));assert.deepEqual(r.payment,data.payment);const old={...data};delete old.payment;assert.equal(pendingPayment(await readOrder(5,mock({success:true,...old}))),null);});
test('samples fetched from Flask and malformed list rejected',async()=>{const m=mock({success:true,data:raw});assert.deepEqual(await readSamples(m),samples);assert.equal(m.calls[0].path,'/api/payment/test-cards');assert.throws(()=>normalizeSamples({cards:[],wallets:[]}));});
test('credit and ATM use selected sample only, not user supplied number',()=>{for(const s of samples.slice(0,2)){const b=paymentBody(data,samples,s.id,'000000');assert.equal(b.payment_type,s.type);assert.deepEqual(b.card_data,{card_number:s.number,expiry_date:s.expiry,cvv:s.cvv});assert.equal(b.otp,'000000');assert.equal(b.transaction_code,data.payment.transaction_code);assert.equal('amount' in b,false);}});
test('wallet uses only sample phone and no card fields',()=>{assert.deepEqual(paymentBody(data,samples,'wallet-test','111111'),{transaction_code:data.payment.transaction_code,payment_type:'WALLET',otp:'111111',wallet_data:{phone:'sample-phone'}});});
test('invalid OTP format, unknown sample or non-pending order cannot submit',()=>{assert.throws(()=>paymentBody(data,samples,'credit-test','123'));assert.throws(()=>paymentBody(data,samples,'missing','111111'));assert.throws(()=>paymentBody({...data,payment:null},samples,'credit-test','111111'));});
test('payment uses CSRF, cookies, single POST and matching transaction response',async()=>{const m=mock({success:true,order_id:5,transaction_code:data.payment.transaction_code});await paySample(data,samples,'credit-test','111111','csrf',m);assert.equal(m.calls.length,1);assert.equal(m.calls[0].path,'/api/payment/process-card');assert.equal(m.calls[0].options.credentials,'same-origin');assert.equal(m.calls[0].options.headers['X-CSRF-Token'],'csrf');const invalid=mock({success:true,order_id:6,transaction_code:data.payment.transaction_code});await assert.rejects(paySample(data,samples,'credit-test','111111','csrf',invalid),e=>e.uncertain);});
test('OTP and insufficient funds errors are server rejections, not a successful payment',async()=>{for(const code of ['INVALID_OTP','INSUFFICIENT_FUNDS'])await assert.rejects(paySample(data,samples,'credit-test','000000','csrf',mock({success:false,error_code:code,message:'Rejected'},400)),e=>e.code===code&&!e.uncertain);});
test('network uncertainty never retries and requires read-back',async()=>{let calls=0;await assert.rejects(paySample(data,samples,'credit-test','111111','csrf',{fetcher:async()=>{calls++;throw Error('offline')}}),e=>e.uncertain);assert.equal(calls,1);});
test('cancel by owner order ID only and requires matching server confirmation',async()=>{const m=mock({success:true,order_id:5,new_status:'CANCELLED'});await cancelPending(data,'csrf',m);assert.equal(m.calls[0].path,'/api/customer/orders/5/cancel');assert.equal(m.calls[0].options.headers['X-CSRF-Token'],'csrf');assert.deepEqual(JSON.parse(m.calls[0].options.body),{});await assert.rejects(cancelPending({...data,order:{...data.order,status:'PAID'}},'csrf',m));await assert.rejects(cancelPending(data,'csrf',mock({success:true,order_id:6,new_status:'CANCELLED'})),e=>e.uncertain);});
test('no CSRF no mutation and non-owner rejection surfaces',async()=>{const m=mock({success:true});await assert.rejects(paySample(data,samples,'credit-test','111111','',m));await assert.rejects(cancelPending(data,'',m));assert.equal(m.calls.length,0);await assert.rejects(cancelPending(data,'csrf',mock({success:false,error:'Not found'},404)),e=>e.status===404);});

import {enteredPaymentBody,payEntered,pendingPaymentIssue} from '../src/lib/paymentApi.js';
const enteredSamples=normalizeSamples({cards:[{id:'card',category:'CREDIT',brand:'Visa',card_number:'4111 1111 1111 1111',expiry_date:'12/30',cvv:'123',otp:'111111'},{id:'atm',category:'ATM',brand:'Napas',card_number:'9704 3666 1234 5678',expiry_date:'03/30',cvv:'',otp:'123456'}],wallets:[{id:'momo',name:'MoMo',phone:'0909999888',otp:'111111'},{id:'zalo',name:'ZaloPay',phone:'0912345678',otp:'111111'}]});
test('manual entry sends entered test card fields instead of overwriting with defaults',()=>{
 const b=enteredPaymentBody(data,enteredSamples,'card',{number:'4111-1111-1111-1111',expiry:'01/25',cvv:'999',otp:'000000'});
 assert.deepEqual(b.card_data,{card_number:'4111111111111111',expiry_date:'01/25',cvv:'999'});assert.equal(b.otp,'000000');assert.equal('amount' in b,false);
});
test('ATM manual entry does not send CVV from another method',()=>{
 const b=enteredPaymentBody(data,enteredSamples,'atm',{number:'9704366612345678',expiry:'03/30',cvv:'999',otp:'123456'});assert.equal(b.payment_type,'ATM');assert.equal(b.card_data.cvv,'');
});
test('wallet manual entry matches selected provider and never includes card data',()=>{
 for(const s of enteredSamples.slice(2)){const b=enteredPaymentBody(data,enteredSamples,s.id,{phone:s.phone,otp:'111111',number:'4111111111111111'});assert.deepEqual(b.wallet_data,{phone:s.phone});assert.equal('card_data' in b,false);}
 assert.throws(()=>enteredPaymentBody(data,enteredSamples,'momo',{phone:'0912345678',otp:'111111'}));
});
test('unknown identity and malformed fields never cause a POST',async()=>{
 const m=mock({success:true});for(const fields of [{number:'1234567890123456',expiry:'12/30',cvv:'123',otp:'111111'},{number:'4111111111111111',expiry:'bad',cvv:'123',otp:'111111'},{number:'4111111111111111',expiry:'12/30',cvv:'',otp:'111111'}])await assert.rejects(payEntered(data,enteredSamples,'card',fields,'csrf',m));assert.equal(m.calls.length,0);
});
test('manual payment verifies response identity and requires pending owner metadata',async()=>{
 const m=mock({success:true,order_id:5,transaction_code:data.payment.transaction_code});await payEntered(data,enteredSamples,'momo',{phone:'0909999888',otp:'111111'},'csrf',m);assert.equal(m.calls.length,1);assert.equal(m.calls[0].options.headers['X-CSRF-Token'],'csrf');
 await assert.rejects(payEntered({...data,payment:null},enteredSamples,'momo',{phone:'0909999888',otp:'111111'},'csrf',m));
 assert.match(pendingPaymentIssue({order:data.order}),/NienLuan_frontend/);assert.match(pendingPaymentIssue({...data,payment:null}),/PENDING/);assert.equal(pendingPaymentIssue(data),'');
});
