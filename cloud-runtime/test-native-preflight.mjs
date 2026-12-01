import test from 'node:test';
import assert from 'node:assert/strict';
import {createNativePreflight} from './native-preflight.mjs';
const owner='pilot',client='client',resource='https://example.invalid/mcp',grantId='grant';
const native={grantId,token:'e30.fixture.signature',session:'00000000-0000-4000-8000-000000000001',exp:2000000000};
const bearer='opaque';
function fixture(){
 let grant={owner,client,resource,grantId},record={...native},calls=0;
 let during=()=>{},result={status:'OK',revision:2,write_authorized:false};
 const preflight=createNativePreflight({owner,client,resource,clock:()=>1999999999000,
   verify:async b=>b===bearer&&grant?{...grant}:null,getNative:async id=>id===grantId&&record?{...record}:null,
   run:async input=>{calls++;assert.deepEqual(input,{token:native.token,session:native.session,exp:native.exp});during();return result;}});
 return {preflight,calls:()=>calls,grant:v=>grant=v,record:v=>record=v,during:v=>during=v,result:v=>result=v};
}
test('exact issuer binding; narrow response only',async()=>{
 const f=fixture();assert.deepEqual(await f.preflight(bearer),{status:'OK',revision:2,write_authorized:false});
 assert.equal(f.calls(),1);
});
test('wrong grant or native scope denied before subprocess',async()=>{
 for(const bad of [null,{owner:'foreign',client,resource,grantId},{owner,client:'foreign',resource,grantId},{owner,client,resource:'foreign',grantId}]){
  const f=fixture();f.grant(bad);await assert.rejects(f.preflight(bearer));assert.equal(f.calls(),0);
 }
 for(const bad of [null,{...native,grantId:'foreign'},{...native,exp:1},{...native,token:'bad'},{...native,session:'bad'}]){
  const f=fixture();f.record(bad);await assert.rejects(f.preflight(bearer));assert.equal(f.calls(),0);
 }
 const f=fixture();await assert.rejects(f.preflight('wrong'));assert.equal(f.calls(),0);
});
test('revocation, replaced native binding and invalid result denied',async()=>{
 const revoked=fixture();revoked.during(()=>revoked.grant(null));await assert.rejects(revoked.preflight(bearer));
 const changed=fixture();changed.during(()=>changed.record({...native,token:'a.b.c'}));await assert.rejects(changed.preflight(bearer));
 for(const result of [{status:'OK',revision:2,write_authorized:true},{status:'OK',revision:-1,write_authorized:false},{status:'OK',revision:2,write_authorized:false,token:'secret'},null]){
  const f=fixture();f.result(result);await assert.rejects(f.preflight(bearer));
 }
});
