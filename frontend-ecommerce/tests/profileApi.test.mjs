import test from 'node:test';
import assert from 'node:assert/strict';
import {profileBody,updateCustomerProfile,AuthError} from '../src/lib/authApi.js';
function mock(body={success:true},status=200){
  const calls=[];
  return {calls,fetcher:async(path,options)=>{calls.push({path,options});return {ok:status>=200&&status<300,status,json:async()=>body};}};
}
test('profile body trims and only allows actual writable fields',()=>{
  assert.deepEqual(profileBody({name:' Nguyễn Văn A ',phone:' 0901234567 ',id:9,email:'test@example.test',role:'ADMIN'}),{full_name:'Nguyễn Văn A',phone:'0901234567'});
});
test('profile validation matches backend length and optional phone',()=>{
  assert.deepEqual(profileBody({name:'A',phone:''}),{full_name:'A',phone:''});
  for(const input of [{name:' ',phone:''},{name:'a'.repeat(121),phone:''},{name:'A',phone:'1'.repeat(31)},{name:1,phone:''},{name:'A',phone:null}]) assert.throws(()=>profileBody(input),AuthError);
});
test('profile PATCH sends CSRF, cookies and no identity/role fields',async()=>{
  const m=mock();
  await updateCustomerProfile({name:'A',phone:'',role:'ADMIN',user_id:5},'csrf-test',m);
  assert.equal(m.calls.length,1);
  const {path,options}=m.calls[0];
  assert.equal(path,'/api/customer/profile');
  assert.equal(options.method,'PATCH');
  assert.equal(options.credentials,'same-origin');
  assert.equal(options.headers['X-CSRF-Token'],'csrf-test');
  assert.deepEqual(JSON.parse(options.body),{full_name:'A',phone:''});
});
test('missing CSRF and invalid fields never send a request',async()=>{
  const m=mock();
  await assert.rejects(updateCustomerProfile({name:'A',phone:''},'',m),AuthError);
  await assert.rejects(updateCustomerProfile({name:'',phone:''},'token',m),AuthError);
  assert.equal(m.calls.length,0);
});
test('server rejects anonymous, CSRF, validation and server errors',async()=>{
  for(const status of [400,401,403,500]) await assert.rejects(updateCustomerProfile({name:'A',phone:''},'token',mock({success:false,error:'Denied'},status)),e=>e instanceof AuthError&&e.status===status);
});
test('network failure does not pretend profile saved or retry PATCH',async()=>{
  let n=0;
  await assert.rejects(updateCustomerProfile({name:'A',phone:''},'token',{fetcher:async()=>{n++;throw Error('offline');}}),AuthError);
  assert.equal(n,1);
});
