import test from 'node:test';
import assert from 'node:assert/strict';
import {createPilotSave} from './pilot-save.mjs';

function fixture(){
 const store=()=>({
  rows:new Map(),
  async find(id){return this.rows.get(id);},
  async upsert(id,doc){if(this.rows.get(id)?.consumed)throw Error('consumed');this.rows.set(id,doc);},
  async consume(id){const row=this.rows.get(id);if(!row||row.consumed)throw Error('consumed');row.consumed=true;}
 });
 const grant={grantId:'grant-1'},native={...grant,session:'session',token:'native-secret',exp:100};
 const item={expression:'item',meaning_vi:'meaning'};
 const document={scope:{auth_session_id:'session'},body:{manifest:{private:'<private>'}}};
 let revoked=false,revision=2,saved=false,failed=false;
 const ops=[];
 const deps={tickets:store(),proposals:store(),locks:store(),clock:()=>1000,
  verify:async b=>!revoked&&b==='bearer'?grant:null,
  preflight:async()=>({revision}),getNative:async()=>native,
  run:async(_native,op,payload)=>{
   ops.push(op);
   if(op==='display'){assert.equal(JSON.parse(JSON.stringify({payload})).payload,null);return item;}
   if(op==='prepare'){assert.deepEqual(payload,item);if(failed)throw Error('capture failed');return {status:'REVIEW_REQUIRED',document};}
   assert.deepEqual(payload,document);
   if(op==='confirmed_finish')saved=true;
   return saved?{status:'SAVE_VERIFIED',revision:3,receipts:[{committed_revision:3}]}:{status:'PENDING'};
  }};
 return {deps,grant,ops,native,expire(){revoked=true;},stale(){revision=3;},fail(){failed=true;}};
}

test('preview is read-only; explicit exact confirmation writes once and retry returns receipt',async()=>{
 const f=fixture(),app=createPilotSave(f.deps);
 const review=await app.tool(f.grant,'bearer','open_pilot_save');
 assert.equal(review.status,'CONFIRM_SAVE_REQUIRED');
 assert.ok(!review.url);
 assert.ok(!JSON.stringify(review).includes('native-secret'));
 assert.deepEqual(f.ops,['display']);
 assert.equal((await app.tool(f.grant,'bearer','get_pilot_save_status')).code,'NO_REVIEW_REQUEST');
 await assert.rejects(()=>app.tool(f.grant,'bearer','confirm_pilot_save',{}),/INVALID/);
 assert.equal((await app.tool(f.grant,'bearer','confirm_pilot_save',{review_id:'0'.repeat(48)})).code,'REOPEN_PREVIEW');
 assert.deepEqual(f.ops,['display']);
 const args={review_id:review.review_id};
 assert.equal((await app.tool(f.grant,'bearer','confirm_pilot_save',args)).status,'SAVE_VERIFIED');
 assert.deepEqual(f.ops,['display','prepare','confirmed_finish']);
 const fresh=createPilotSave(f.deps);
 assert.equal((await fresh.tool(f.grant,'bearer','confirm_pilot_save',args)).status,'SAVE_VERIFIED');
 assert.deepEqual(f.ops,['display','prepare','confirmed_finish','status']);
 f.expire();await assert.rejects(()=>fresh.tool(f.grant,'bearer','confirm_pilot_save',args),/AUTH_CHANGED/);
});
test('changed native binding and stale revision prevent capture',async()=>{
 const f=fixture(),app=createPilotSave(f.deps);
 const review=await app.tool(f.grant,'bearer','open_pilot_save');
 f.native.token='changed';
 assert.equal((await app.tool(f.grant,'bearer','confirm_pilot_save',{review_id:review.review_id})).code,'REOPEN_PREVIEW');
 f.stale();assert.equal((await app.tool(f.grant,'bearer','open_pilot_save')).code,'PILOT_BASELINE_CHANGED');
 assert.deepEqual(f.ops,['display']);
});
test('failed capture is not repeated blindly',async()=>{
 const f=fixture(),app=createPilotSave(f.deps);
 const review=await app.tool(f.grant,'bearer','open_pilot_save');f.fail();
 const args={review_id:review.review_id};
 assert.equal((await app.tool(f.grant,'bearer','confirm_pilot_save',args)).code,'VERIFY_BEFORE_RETRY');
 assert.equal((await app.tool(f.grant,'bearer','confirm_pilot_save',args)).code,'VERIFY_BEFORE_RETRY');
 assert.deepEqual(f.ops,['display','prepare']);
});
