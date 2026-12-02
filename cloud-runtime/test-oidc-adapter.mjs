import test from 'node:test';
import assert from 'node:assert/strict';
import {createPersistentAdapter} from './oidc-adapter.mjs';
import {renewableNative} from './native-read.mjs';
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

test('ten-year pilot artifact retention uses encrypted storage',async()=>{
 let wire;
 const A=createPersistentAdapter({key,request:async d=>{wire=d;return null;}});
 const a=new A('NativeSession');
 await a.upsert('g',{grantId:'g',refreshToken:'private-rotating-token'},10*365*86400);
 assert.equal(wire.ttl,315360000);
 assert.ok(!JSON.stringify(wire).includes('private-rotating-token'));
 await assert.rejects(()=>a.upsert('g',{},315360001));
});
test('expired native JWT renews once for concurrent calls without changing session',async()=>{
 let now=100,calls=0,writes=0;
 let record={grantId:'g',token:'old',session:'same',exp:99,refreshToken:'old-refresh',validUntil:10000};
 const store={find:async()=>record,upsert:async(id,value,ttl)=>{assert.equal(id,'g');assert.equal(ttl,10000-now);record=value;writes++;}};
 const renew=renewableNative({store,clock:()=>now,refresh:async old=>{calls++;assert.equal(old.refreshToken,'old-refresh');return {token:'new',session:'same',exp:200,refreshToken:'new-refresh'};}});
 const [a,b]=await Promise.all([renew('g'),renew('g')]);
 assert.deepEqual(a,b);assert.equal(a.token,'new');assert.equal(a.refreshToken,'new-refresh');assert.equal(a.validUntil,10000);
 assert.equal(calls,1);assert.equal(writes,1);
 await renew('g');assert.equal(calls,1);
 now=201;record={...record,validUntil:200};assert.equal(await renew('g'),null);
});
test('renewal denies session substitution, missing legacy credential and storage rejection',async()=>{
 let record={grantId:'g',token:'old',session:'same',exp:99,refreshToken:'r',validUntil:10000};
 const store={find:async()=>record,upsert:async()=>{throw Error('revoked');}};
 const clock=()=>100;
 const wrong=renewableNative({store,clock,refresh:async()=>({token:'x',session:'other',exp:200,refreshToken:'r2'})});
 await assert.rejects(()=>wrong('g'),/BINDING_CHANGED/);
 const correct=renewableNative({store,clock,refresh:async()=>({token:'x',session:'same',exp:200,refreshToken:'r2'})});
 await assert.rejects(()=>correct('g'),/revoked/);
 record={grantId:'g',session:'same',exp:99};assert.equal(await correct('g'),null);
 record=null;assert.equal(await correct('g'),null);
});

test('assessment recovery rotates locator with exact ciphertext CAS, retains draft',async()=>{
 const rows=new Map(),calls=[];
 const A=createPersistentAdapter({key,request:async d=>{calls.push(d.op);if(d.op==='upsert'){rows.set(d.id,{id:d.id,sealed:d.sealed,grant:d.grant,consumed:null});return null;}if(d.op==='find_study_review')return [...rows.values()].find(r=>r.grant===d.id)??null;if(d.op==='rotate_study_review'){const r=rows.get(d.id);assert.equal(r.grant,d.grant);assert.equal(r.sealed,d.old_sealed);rows.delete(d.id);rows.set(d.new_id,{...r,id:d.new_id,sealed:d.sealed});return null;}if(d.op==='find')return rows.get(d.id)??null;throw Error('unexpected');}});
 const a=new A('StudyTicket');await a.upsert('old',{grantId:'g',draft:{exact:true},secretHash:'old'},600);
 const res=await a.recoverAssessment('g','new',old=>({ticket:{...old,secretHash:'new'},output:{status:'CONFIRM_SAVE_REQUIRED'}}));
 assert.equal(res.output.status,'CONFIRM_SAVE_REQUIRED');assert.equal(await a.find('old'),undefined);assert.deepEqual((await a.find('new')).draft,{exact:true});assert.equal((await a.find('new')).secretHash,'new');assert.deepEqual(calls.slice(0,3),['upsert','find_study_review','rotate_study_review']);
});
