import test from 'node:test';
import assert from 'node:assert/strict';
import { nativeUrl, managementLinks } from '../src/lib/nativePages.js';
test('local Flask links only allow known native routes',()=>{assert.equal(nativeUrl('/products/1'),'http://127.0.0.1:5000/products/1');assert.equal(nativeUrl('/customer'),'http://127.0.0.1:5000/customer');for(const p of ['//evil.invalid','/../admin/dashboard','/products/mock','/staff/unknown','https://evil.invalid'])assert.throws(()=>nativeUrl(p));});
test('role navigation matches existing Flask page guards',()=>{assert.deepEqual(managementLinks('CUSTOMER').map(x=>x.path),['/customer']);assert.deepEqual(managementLinks('STAFF').map(x=>x.path),['/staff/products','/staff/orders']);assert.equal(managementLinks('ADMIN').length,3);assert.deepEqual(managementLinks(null),[]);});
