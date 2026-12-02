import test from 'node:test';
import assert from 'node:assert/strict';
import {createPilotSave} from './pilot-save.mjs';

function fixture(){
 const clock=()=>1000;
 const store=()=>({
  rows:new Map(),
  async find(id){return this.rows.get(id);},
  async upsert(id,doc){if(this.rows.get(id)?.consumed)throw Error('consumed');this.rows.set(id,doc);},
  async consume(id){const row=this.rows.get(id);if(!row||row.consumed)throw Error('consumed');row.consumed=true;}
 });
 const grant={grantId:'grant-1'},native={...grant,session:'session',token:'native-secret',exp:100};
 const document={scope:{auth_session_id:'session'},body:{manifest:{private:'<private>'}}};
 let revoked=false,auth=true,preflightRevision=2;
 const ops=[];
 const deps={origin:'https://candidate.invalid',key:'0'.repeat(64),tickets:store(),proposals:store(),locks:store(),
  verify:async b=>!revoked&&b==='bearer'?grant:null,
  preflight:async()=>({revision:preflightRevision}),getNative:async()=>native,authenticate:async p=>auth&&p==='password',
  run:async(_native,op,payload)=>{
   ops.push(op);
   if(op==='display'){
    // Match the actual Node -> Python worker's required JSON envelope.
    const wire=JSON.parse(JSON.stringify({native:_native,payload}));
    assert.ok(Object.hasOwn(wire,'payload'));
    assert.equal(wire.payload,null);
    return {expression:'item',meaning_vi:'meaning'};
   }
   if(op==='prepare'){assert.deepEqual(payload,{expression:'item',meaning_vi:'meaning'});return {status:'REVIEW_REQUIRED',document};}
   assert.deepEqual(payload,document);
   const saved=op==='finish'||ops.includes('finish');
   return saved?{status:'SAVE_VERIFIED',revision:3,receipts:[{committed_revision:3}]}:{status:'PENDING'};
  },
  html:(_,body)=>body,json:(_,status,body)=>({status,body}),form:async req=>new URLSearchParams(req.form),
  escapeHtml:value=>value.replaceAll('<','&lt;'),clock};
 return {deps,grant,ops,native,expire(){revoked=true;},badPassword(){auth=false;},stale(){preflightRevision=3;}};
}

test('private acknowledgement, durable single capture, exact restart execution and status',async()=>{
 const f=fixture();
 const app=createPilotSave(f.deps);
 const link=await app.tool(f.grant,'bearer','open_pilot_save');
 assert.equal(link.status,'PRIVATE_REVIEW_REQUIRED');
 assert.ok(!JSON.stringify(link).includes('native-secret'));
 const id=link.url.split('/').at(-1);
 const page=await app.page({method:'GET'},null,id);
 const csrf=/name="csrf" value="([a-f0-9]+)"/.exec(page)[1];
 const post=(app,action,password='password',seen='yes')=>app.page({method:'POST',form:{csrf,action,password,seen}},null,id);
 assert.equal((await post(app,'prepare','password','no')).status,409);
 assert.equal((await post(app,'prepare','wrong')).status,403);
 assert.deepEqual(f.ops,['display']);
 const review=await post(app,'prepare');
 assert.match(review,/Independent approval request/);
 assert.match(review,/&lt;private>/);
 assert.ok(!review.includes('native-secret'));
 const fresh=createPilotSave(f.deps);
 assert.equal((await post(fresh,'prepare')).status,409);
 assert.equal((await fresh.tool(f.grant,'bearer','get_pilot_save_status')).status,'PENDING');
 assert.match(await post(fresh,'finish'),/SAVE_VERIFIED/);
 assert.deepEqual(f.ops,['display','prepare','status','finish']);
 f.expire();
 await assert.rejects(()=>post(fresh,'finish'),/EXPIRED/);
 assert.equal(f.ops.length,4);
 const renewedGrant={grantId:'renewed-grant'};
 const renewed=createPilotSave({...f.deps,getNative:async()=>({...f.native,grantId:renewedGrant.grantId})});
 assert.equal((await renewed.tool(renewedGrant,'new-bearer','get_pilot_save_status')).status,'SAVE_VERIFIED');
 assert.equal(f.ops.at(-1),'status');
});

test('stale baseline and changed native binding fail before capture',async()=>{
 const f=fixture(),app=createPilotSave(f.deps);
 const link=await app.tool(f.grant,'bearer','open_pilot_save');
 f.native.token='replaced-native';
 await assert.rejects(()=>app.page({method:'GET'},null,link.url.split('/').at(-1)),/CHANGED/);
 f.stale();
 assert.equal((await app.tool(f.grant,'bearer','open_pilot_save')).code,'PILOT_BASELINE_CHANGED');
 assert.deepEqual(f.ops,['display']);
});
