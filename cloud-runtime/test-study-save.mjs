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
test('approve once and reconcile read-only',async()=>{const {call,calls}=fixture();const p=await call('prepare_study_save',args);const a={review_id:p.structuredContent.review_id,confirmation_token:p._meta.confirmation_token,decision:'approve'};await call('confirm_study_save',a);await call('confirm_study_save',a);assert.deepEqual(calls,['study_preview','study_confirm','study_status']);assert.deepEqual(studyTools.find(t=>t.name==='confirm_study_save')._meta.ui.visibility,['app']);});
test('unsupported work blocks the entire preview',async()=>{const {call,calls}=fixture();assert.equal((await call('prepare_study_save',{...args,has_unsupported_work:true})).structuredContent.code,'EXERCISE_OR_ERROR_NOT_QUALIFIED');assert.equal(calls.length,0);});

test('preview remains valid after 4 minutes and native token renewal',async()=>{let now=Date.now(),token='first';const grant={owner:'owner',grantId:'grant',resource:'resource',client:'client'},calls=[];const {tool}=createStudySave({tickets:new Store(),decisions:new Store(),verify:async()=>grant,getNative:async()=>({grantId:'grant',session:'stable',token,exp:now/1000+600}),clock:()=>now,run:async(n,op,p)=>{calls.push(op);return op==='study_preview'?{status:'REVIEW_REQUIRED',draft:{exact:true},items:p.item_ids.map(item_id=>({item_id})),revision:3,expected_final_revision:4}:{status:'SAVE_VERIFIED',revision:4}}});const p=await tool(grant,'bearer','prepare_study_save',args);now+=5*60000;token='renewed';const q=await tool(grant,'bearer','confirm_study_save',{review_id:p.structuredContent.review_id,confirmation_token:p._meta.confirmation_token,decision:'approve'});assert.equal(q.structuredContent.status,'SAVE_VERIFIED');assert.deepEqual(calls,['study_preview','study_confirm']);});

test('private exercise is single-use and never exposes capability or accepts model grade',async()=>{
 const grant={owner:'owner',grantId:'grant',resource:'resource',client:'client'},calls=[];
 const {tool}=createStudySave({tickets:new Store(),decisions:new Store(),exercises:new Store(),verify:async()=>grant,getNative:async()=>({grantId:'grant',session:'session',token:'native',exp:Date.now()/1000+600}),run:async(n,op,p)=>{calls.push(op);if(op==='exercise_open')return {status:'EXERCISE_READY',prompt:'Complete the blank.',revision:19,exercise_ref:'slot'};assert.equal(op,'exercise_preview');assert.equal(p.response,'actual response');assert.equal(p.revision,19);return {status:'PENDING',code:'STUDY_ASSESSMENT_SAVE_NOT_QUALIFIED',write_performed:false};}});
 const open=await tool(grant,'bearer','open_study_exercise',{}),id=open.structuredContent.exercise_id,token=open._meta.exercise_token;
 assert(!JSON.stringify(open.structuredContent).includes(token));
 const args={exercise_id:id,exercise_token:token,response:'actual response',mode:'independent'};
 assert.equal((await tool(grant,'bearer','submit_study_exercise',{...args,outcome:'recalled'})).structuredContent.code,'STUDY_ARGUMENTS_INVALID');
 assert.equal((await tool(grant,'bearer','submit_study_exercise',{...args,exercise_token:'0'.repeat(64)})).structuredContent.code,'EXERCISE_TOKEN_INVALID');
 assert.equal((await tool(grant,'bearer','submit_study_exercise',args)).structuredContent.code,'STUDY_ASSESSMENT_SAVE_NOT_QUALIFIED');
 assert.equal((await tool(grant,'bearer','submit_study_exercise',args)).structuredContent.code,'EXERCISE_ALREADY_SUBMITTED');
 assert.deepEqual(calls,['exercise_open','exercise_preview']);
 assert.deepEqual(studyTools.find(t=>t.name==='submit_study_exercise')._meta.ui.visibility,['app']);
});

test('recover exact unconsumed assessment without rerunning grading or save',async()=>{
 const grant={owner:'owner',grantId:'grant',resource:'resource',client:'client'};
 const {createHash}=await import('node:crypto');const digest=s=>createHash('sha256').update(s).digest('hex');
 const old={grantId:'grant',owner:'owner',sessionBinding:digest('session'),expiresAt:Date.now()+600000,secretHash:'old',
 draft:{manifest:{initial_owner_revision:19},records:[{event:{event_type:'ITEM_ASSESSED',source:{item_id:'VOC-AUTH-EDU-001'},expected_revision:19,payload:{outcome:'recalled',assistance:'none'}},observation:{activity_ref:'EX-AUTH-VOC-EDU-01:3',exercise_id:'old'}}]}};
 const tickets=new Store(),calls=[];tickets.recoverAssessment=async(g,id,fn)=>{assert.equal(g,'grant');const v=fn(old);await tickets.upsert(id,v.ticket);return {output:v.output};};
 const {tool}=createStudySave({tickets,decisions:new Store(),exercises:new Store(),verify:async()=>grant,getNative:async()=>({grantId:'grant',session:'session',token:'native',exp:Date.now()/1000+600}),run:async(n,op,p)=>{calls.push(op);assert.equal(op,'study_confirm');assert.deepEqual(p,old.draft);return {status:'SAVE_VERIFIED',revision:20,receipts:[{}]};}});
 const q=await tool(grant,'bearer','open_study_exercise',{});assert.equal(q.structuredContent.status,'CONFIRM_SAVE_REQUIRED');assert.equal(q.structuredContent.revision,19);assert.equal(q.structuredContent.items[0].outcome,'recalled');assert.deepEqual(calls,[]);
 assert.equal((await tool(grant,'bearer','confirm_study_save',{review_id:q.structuredContent.review_id,confirmation_token:q._meta.confirmation_token,decision:'approve'})).structuredContent.status,'SAVE_VERIFIED');assert.deepEqual(calls,['study_confirm']);
});

test('recover paired assessment and error with one unchanged draft',async()=>{
 const grant={owner:'owner',grantId:'grant',resource:'resource',client:'client'};
 const {createHash}=await import('node:crypto');const digest=s=>createHash('sha256').update(s).digest('hex');
 const source={item_id:'VOC-AUTH-EDU-001'},intro='intro';
 const old={grantId:'grant',owner:'owner',sessionBinding:digest('session'),expiresAt:Date.now()+600000,secretHash:'old',
 draft:{manifest:{initial_owner_revision:20},records:[{event:{event_type:'ITEM_ASSESSED',source,expected_revision:20,payload:{outcome:'failed',assistance:'none'}},observation:{activity_ref:'EX-AUTH-VOC-EDU-01:3',exercise_id:'old'},introduction_event_id:intro},{event:{event_type:'ERROR_OBSERVED',source,expected_revision:21,payload:{original_answer:'cramming',verified_correction:'cram',category:'word_form'}},introduction_event_id:intro}]}};
 const tickets=new Store(),calls=[];tickets.recoverAssessment=async(g,id,fn)=>{const v=fn(old);await tickets.upsert(id,v.ticket);return {output:v.output};};
 const {tool}=createStudySave({tickets,decisions:new Store(),exercises:new Store(),verify:async()=>grant,getNative:async()=>({grantId:'grant',session:'session',token:'native',exp:Date.now()/1000+600}),run:async(n,op,p)=>{calls.push(op);assert.equal(op,'study_confirm');assert.deepEqual(p,old.draft);return {status:'SAVE_VERIFIED',revision:22,receipts:[{},{}]};}});
 const q=await tool(grant,'bearer','open_study_exercise',{});assert.equal(q.structuredContent.status,'CONFIRM_SAVE_REQUIRED');assert.equal(q.structuredContent.expected_final_revision,22);assert.equal(q.structuredContent.items[0].submitted_answer,'cramming');assert.equal(q.structuredContent.items[1].event_type,'ERROR_OBSERVED');assert.deepEqual(calls,[]);
 const saved=await tool(grant,'bearer','confirm_study_save',{review_id:q.structuredContent.review_id,confirmation_token:q._meta.confirmation_token,decision:'approve'});assert.equal(saved.structuredContent.receipts.length,2);assert.deepEqual(calls,['study_confirm']);
});
