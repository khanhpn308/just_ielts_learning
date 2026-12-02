import test from 'node:test';
import assert from 'node:assert/strict';
import {createStudySave,studyTools} from './study-save.mjs';
class Store{m=new Map();async find(id){return this.m.get(id)}async upsert(id,v){this.m.set(id,v)}async consume(id){const v=this.m.get(id);if(!v||v.consumed)throw Error('consumed');this.m.set(id,{...v,consumed:true});}}
function fixture(){
 const grant={owner:'owner',grantId:'grant',resource:'resource',client:'client'};
 const calls=[],tickets=new Store(),decisions=new Store();
 const tool=createStudySave({tickets,decisions,verify:async()=>grant,getNative:async()=>({grantId:'grant',session:'session',token:'native',exp:Date.now()/1000+600}),run:async(n,op,p)=>{calls.push(op);return op==='study_preview'?{status:'REVIEW_REQUIRED',draft:{exact:true},items:p.item_ids.map(item_id=>({item_id})),revision:3,expected_final_revision:4}:{status:'SAVE_VERIFIED',receipts:[{}],revision:4}}}).tool;
 return {call:(name,args)=>tool(grant,'bearer',name,args),calls};
}
const args={item_ids:['VOC-AUTH-EDU-001'],has_unsupported_work:false};
test('private capability, preview only, decline never writes',async()=>{const {call,calls}=fixture();const p=await call('prepare_study_save',args);assert.equal(p.structuredContent.status,'CONFIRM_SAVE_REQUIRED');const id=p.structuredContent.review_id,token=p._meta.confirmation_token;assert(!JSON.stringify(p.structuredContent).includes(token));assert(!JSON.stringify(p.content).includes(token));assert.deepEqual(calls,['study_preview']);assert.equal((await call('confirm_study_save',{review_id:id,confirmation_token:'0'.repeat(64),decision:'approve'})).structuredContent.code,'CONFIRMATION_INVALID');assert.equal((await call('confirm_study_save',{review_id:id,confirmation_token:token,decision:'decline'})).structuredContent.status,'DECLINED');await call('confirm_study_save',{review_id:id,confirmation_token:token,decision:'approve'});assert.deepEqual(calls,['study_preview']);});
test('approve once and reconcile read-only',async()=>{const {call,calls}=fixture();const p=await call('prepare_study_save',args);const a={review_id:p.structuredContent.review_id,confirmation_token:p._meta.confirmation_token,decision:'approve'};await call('confirm_study_save',a);await call('confirm_study_save',a);assert.deepEqual(calls,['study_preview','study_confirm','study_status']);assert.deepEqual(studyTools[1]._meta.ui.visibility,['app']);});
test('unsupported work blocks the entire preview',async()=>{const {call,calls}=fixture();assert.equal((await call('prepare_study_save',{...args,has_unsupported_work:true})).structuredContent.code,'EXERCISE_OR_ERROR_NOT_QUALIFIED');assert.equal(calls.length,0);});
