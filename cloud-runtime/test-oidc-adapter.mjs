import test from 'node:test';
import assert from 'node:assert/strict';
import {createPersistentAdapter} from './oidc-adapter.mjs';
const key='01'.repeat(32);
test('encrypted artifacts survive adapter reconstruction, reject tamper and wrong key',async()=>{
 const rows=new Map();let last;
 const request=async d=>{last=d;const k=d.model+':'+d.id;
  if(d.op==='upsert'){rows.set(k,{id:d.id,sealed:d.sealed,consumed:null,uid:d.uid,code:d.code});return null;}
  if(d.op==='find')return rows.get(k)??null;
  if(d.op==='find_uid')return [...rows.values()].find(r=>r.uid===d.id)??null;
  if(d.op==='consume'){rows.get(k).consumed=123;return null;}
  if(d.op==='destroy'){rows.delete(k);return null;}
 };
 const A=createPersistentAdapter({key,request}),a=new A('Session');
 const data={uid:'private-uid',accountId:'private-account',secret:'private-token'};
 await a.upsert('private-id',data,600);
 for(const word of ['private-uid','private-account','private-token','private-id'])assert.ok(!JSON.stringify(last).includes(word));
 const B=createPersistentAdapter({key,request}),b=new B('Session');
 assert.deepEqual(await b.find('private-id'),data);
 assert.deepEqual(await b.findByUid('private-uid'),data);
 await b.consume('private-id');assert.equal((await a.find('private-id')).consumed,123);
 const row=[...rows.values()][0],old=row.sealed;
 row.sealed=Buffer.alloc(64).toString('base64url');await assert.rejects(()=>b.find('private-id'));row.sealed=old;
 const C=createPersistentAdapter({key:'02'.repeat(32),request});assert.equal(await new C('Session').find('private-id'),undefined);
 await a.destroy('private-id');assert.equal(await b.find('private-id'),undefined);
 await assert.rejects(()=>a.upsert('x',data,0));
});
