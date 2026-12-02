import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import {createReadMcp,createGrantVerifier} from './mcp-read.mjs';
const origin='https://example.invalid',resource=origin+'/mcp',owner='owner',client='client',grantId='grant';
const bearer='token_0123456789abc';
test('exact OAuth grant, audience, subject, scope and revocation',async()=>{
  const token={isExpired:false,accountId:owner,clientId:client,aud:resource,scopes:new Set(['learner:read']),grantId};
  const grant={isExpired:false,accountId:owner,clientId:client};
  let revoked=false;
  const verify=createGrantVerifier({provider:{AccessToken:{find:async x=>x===bearer?token:null},Grant:{find:async()=>revoked?null:grant}},resource,client,owner});
  assert.deepEqual(await verify(bearer),{owner,client,grantId,resource});
  for(const [key,bad] of [['aud','https://foreign.invalid/mcp'],['aud',[resource,'foreign']],['accountId','foreign'],['clientId','foreign'],['scopes',new Set()],['isExpired',true]]){
    const old=token[key];token[key]=bad;assert.equal(await verify(bearer),null);token[key]=old;
  }
  revoked=true;assert.equal(await verify(bearer),null);
});
test('MCP read rejects unauthenticated calls, writes, injected owner and revoked grant',async()=>{
  let active=true,reads=0,revokeDuringRead=false;
  const auth={owner,client,grantId,resource};
  const route=createReadMcp({origin,issuer:origin,verify:async x=>x===bearer&&active?auth:null,read:async(a,name)=>{assert.equal(a,auth);reads++;if(revokeDuringRead)active=false;return {status:'OK',operation:name,revision:2,records:[]};}});
  const server=http.createServer(route);
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  try{
    const base='http://127.0.0.1:'+server.address().port;
    const call=(method,params,token=bearer,extra={})=>fetch(base+'/mcp',{method:'POST',headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{}),...extra},body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})});
    const metadata=await (await fetch(base+'/.well-known/oauth-protected-resource/mcp')).json();
    assert.equal(metadata.resource,resource);
    const initial=await (await call('initialize',{},null)).json();
    assert.deepEqual(initial.result.capabilities,{tools:{}});
    const unauth=await call('tools/list',{},null);
    assert.equal(unauth.status,200);
    const discovered=(await unauth.json()).result.tools;
    assert.deepEqual(discovered.map(x=>x.name),['get_my_profile','get_progress_summary']);
    for(const tool of discovered)assert.deepEqual(tool.securitySchemes,[{type:'oauth2',scopes:['learner:read']}]);
    for(const token of [null,'invalid_token_0123456789']){
      const denied=(await (await call('tools/call',{name:'get_my_profile'},token)).json()).result;
      assert.equal(denied.isError,true);
      assert.match(denied._meta['mcp/www_authenticate'][0],/resource_metadata/);
      assert.ok(!denied.structuredContent);
    }
    assert.equal((await call('tools/list',{},bearer,{Origin:'https://foreign.invalid'})).status,403);
    const list=(await (await call('tools/list',{})).json()).result.tools.map(x=>x.name);
    assert.deepEqual(list,['get_my_profile','get_progress_summary']);
    for(const params of [{name:'save_progress'},{name:'get_my_profile',arguments:{owner:'foreign'}}])assert.equal((await (await call('tools/call',params)).json()).error.code,-32602);
    assert.equal(reads,0);
    assert.equal((await (await call('tools/call',{name:'get_my_profile'})).json()).result.structuredContent.revision,2);
    revokeDuringRead=true;
    const revoked=(await (await call('tools/call',{name:'get_progress_summary'})).json()).result;
    assert.equal(revoked.isError,true);assert.ok(revoked._meta['mcp/www_authenticate']);assert.ok(!revoked.structuredContent);
    assert.equal(reads,2);
  }finally{await new Promise(resolve=>server.close(resolve));}
});

test('candidate exposes preview and confirmed write with only review identifier input',async()=>{
  const auth={owner,client,grantId,resource};
  const observed=[];
  const server=http.createServer(createReadMcp({origin,issuer:origin,
    verify:async token=>token===bearer?auth:null,read:async()=>assert.fail('read was not requested'),
    pilotSave:async(...args)=>{observed.push(args);return {status:'CONFIRM_SAVE_REQUIRED'};}
  }));
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  try{
    const call=async(method,params,token=bearer)=>(await fetch('http://127.0.0.1:'+server.address().port+'/mcp',{
      method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},
      body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})})).json();
    assert.deepEqual((await call('tools/list',{})).result.tools.map(x=>x.name),
      ['get_my_profile','get_progress_summary','open_pilot_save','confirm_pilot_save','get_pilot_save_status']);
    assert.equal((await call('tools/call',{name:'open_pilot_save',arguments:{approved:true}})).error.code,-32602);
    assert.equal((await call('tools/call',{name:'confirm_save'})).error.code,-32602);
    assert.equal((await call('tools/call',{name:'open_pilot_save'},'foreign_token_12345678')).result.isError,true);
    assert.deepEqual((await call('tools/call',{name:'open_pilot_save'})).result.structuredContent,
      {status:'CONFIRM_SAVE_REQUIRED'});
    assert.deepEqual(observed,[[auth,bearer,'open_pilot_save',{}]]);
    const listing=(await call('tools/list',{})).result.tools;
    assert.equal(listing.find(x=>x.name==='open_pilot_save').annotations.readOnlyHint,true);
    assert.equal(listing.find(x=>x.name==='confirm_pilot_save').annotations.readOnlyHint,false);
    assert.equal((await call('tools/call',{name:'confirm_pilot_save',arguments:{approved:true}})).error.code,-32602);
    const id='a'.repeat(48);
    assert.equal((await call('tools/call',{name:'confirm_pilot_save',arguments:{review_id:id}})).result.structuredContent.status,'CONFIRM_SAVE_REQUIRED');
    assert.deepEqual(observed[1],[auth,bearer,'confirm_pilot_save',{review_id:id}]);
  }finally{await new Promise(resolve=>server.close(resolve));}
});

test('recovery tools are candidate-only and owner-bound; reject injected identity',async()=>{
 const auth={owner,client,grantId,resource};let calls=0;
 const route=createReadMcp({origin,issuer:origin,verify:async t=>t===bearer?auth:null,
  read:async()=>assert.fail('unexpected read'),
  recoveryRead:async(a,name)=>{assert.equal(a,auth);calls++;return {status:'OK',source:'supabase_p05',operation:name,write_performed:false};}});
 const server=http.createServer(route);
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 try{
  const call=async(method,params,token=bearer)=>(await fetch('http://127.0.0.1:'+server.address().port+'/mcp',{
   method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},
   body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})})).json();
  const names=(await call('tools/list',{})).result.tools;
  for(const name of ['resume_learning','get_due_reviews','get_learning_history','get_error_log','get_study_plan']){
   assert.equal(names.find(x=>x.name===name).annotations.readOnlyHint,true);
   assert.equal((await call('tools/call',{name,arguments:{owner:'other'}})).error.code,-32602);
   assert.equal((await call('tools/call',{name},'foreign_token_12345678')).result.isError,true);
   assert.equal((await call('tools/call',{name})).result.structuredContent.operation,name);
  }
  assert.equal(calls,5);
 }finally{await new Promise(resolve=>server.close(resolve));}
});

test('scoped context is opt-in, authorized, validated, one read and revocation-safe',async()=>{
 const auth={owner,client,grantId,resource};let calls=0,active=true,revoke=false;
 const result={version:'learning-context-v1',operation:'get_learning_context',source:'supabase_p05',
 intent:'review_due',status:'OK',revision:20,timezone:'Asia/Ho_Chi_Minh',write_performed:false,
 logical_learner_reads:1,internal_p05_calls:2,sections:{due_reviews:{status:'OK',revision:20,records:[]}},limitations:[],unavailable_sections:[]};
 const server=http.createServer(createReadMcp({origin,issuer:origin,verify:async t=>active&&t===bearer?auth:null,
 read:async()=>assert.fail('legacy read'),contextRead:async(a,args)=>{assert.equal(a,auth);calls++;
 assert.deepEqual(args,{intent:'review_due',scope:{include_errors:false}});if(revoke)active=false;return result;}}));
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 try{
 const rpc=async(method,params,token=bearer)=>(await fetch('http://127.0.0.1:'+server.address().port+'/mcp',{method:'POST',
 headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})})).json();
 const call=(args,token=bearer)=>rpc('tools/call',{name:'get_learning_context',arguments:args},token);
 assert.ok((await rpc('tools/list',{})).result.tools.some(t=>t.name==='get_learning_context'&&t.annotations.readOnlyHint));
 for(const args of [{},{intent:'learn'},{intent:'profile',scope:{owner:'x'}},{intent:'review_due',scope:null},{intent:'review_due',scope:{include_errors:'false'}},{intent:'profile',owner:'x'}])
 assert.equal((await call(args)).error.code,-32602);
 const args={intent:'review_due',scope:{include_errors:false}};
 assert.equal((await call(args,'foreign_token_12345678')).result.isError,true);assert.equal(calls,0);
 assert.deepEqual((await call(args)).result.structuredContent,result);assert.equal(calls,1);
 result.sections.due_reviews.revision=19;assert.equal((await call(args)).result.isError,true);
 result.sections.due_reviews.revision=20;revoke=true;assert.equal((await call(args)).result.isError,true);
 assert.equal(calls,3);
 }finally{await new Promise(resolve=>server.close(resolve));}
});
