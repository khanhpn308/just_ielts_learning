// Native synthetic owner authentication and narrow P05 retrieval.
import {validContextArgs,validContextResult} from './learning-context.mjs';
const ORIGIN='https://lltwknjrtxqmsosmjuwv.supabase.co';
export const OWNER='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d';
const EMAIL='pilot-learner@example.com', VERSION='selective-retrieval-v1';
export function nativeReader(key){
 if(!/^sb_publishable_[A-Za-z0-9_-]+$/.test(key||''))throw new Error('CLOUD_PUBLISHABLE_KEY_REQUIRED');
 async function call(path,method,body,bearer,schema){
  const headers={apikey:key,Accept:'application/json'};
  if(bearer)headers.Authorization='Bearer '+bearer;
  if(body!==undefined)headers['Content-Type']='application/json';
  if(schema)headers['Content-Profile']=schema;
  const response=await fetch(ORIGIN+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),redirect:'error',signal:AbortSignal.timeout(12000)});
  if(!response.ok)throw new Error('NATIVE_AUTH_OR_READ_DENIED');
  if(response.status===204)return null;
  const reader=response.body?.getReader();if(!reader)return null;
  const chunks=[];let size=0;
  try{for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>131072)throw new Error('NATIVE_RESPONSE_LIMIT');chunks.push(Buffer.from(value));}return size?JSON.parse(Buffer.concat(chunks).toString('utf8')):null;}finally{await reader.cancel().catch(()=>{});}
 }
 function claims(token){
  if(typeof token!=='string'||token.length>8192||!/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token))throw new Error('NATIVE_TOKEN_DENIED');
  const c=JSON.parse(Buffer.from(token.split('.')[1],'base64url').toString('utf8'));
  if(c.sub!==OWNER||c.iss!==ORIGIN+'/auth/v1'||c.aud!=='authenticated'||c.role!=='authenticated'||c.is_anonymous!==false||Object.hasOwn(c,'client_id')||!Number.isSafeInteger(c.exp)||c.exp*1000<=Date.now()||!/^[0-9a-f-]{36}$/.test(c.session_id||''))throw new Error('NATIVE_IDENTITY_DENIED');
  return {session:c.session_id,exp:c.exp};
 }
 async function verify(token){const c=claims(token),user=await call('/auth/v1/user','GET',undefined,token);if(user?.id!==OWNER)throw new Error('NATIVE_IDENTITY_DENIED');return c;}
 async function login(password){
  if(typeof password!=='string'||!password||password.length>256)throw new Error('LOGIN_DENIED');
  const result=await call('/auth/v1/token?grant_type=password','POST',{email:EMAIL,password});
  const token=result?.access_token, c=await verify(token);
  return {token,...c,refreshToken:refreshValue(result)};
 }
 function refreshValue(result){
  const value=result?.refresh_token;
  if(typeof value!=='string'||!value||value.length>8192)throw new Error('NATIVE_REFRESH_TOKEN_REQUIRED');
  return value;
 }
 async function refresh(previous){
  const result=await call('/auth/v1/token?grant_type=refresh_token','POST',{refresh_token:refreshValue({refresh_token:previous.refreshToken})});
  const token=result?.access_token,c=await verify(token);
  if(c.session!==previous.session||c.exp<=previous.exp)throw new Error('NATIVE_REFRESH_BINDING_CHANGED');
  return {token,...c,refreshToken:refreshValue(result)};
 }
 async function logout(token){await call('/auth/v1/logout?scope=local','POST',undefined,token);}
 async function read(session,name){
  if(!['get_my_profile','get_progress_summary'].includes(name))throw new Error('NATIVE_OPERATION_DENIED');
  const c=await verify(session.token);if(c.session!==session.session||c.exp!==session.exp)throw new Error('NATIVE_SESSION_CHANGED');
  const today=new Date(Date.now()+7*3600000).toISOString().slice(0,10);
  const to=new Date(Date.parse(today+'T00:00:00Z')+86400000).toISOString().slice(0,10);
  const from=new Date(Date.parse(today+'T00:00:00Z')-29*86400000).toISOString().slice(0,10);
  const filters=name==='get_progress_summary'?{from,to,grain:'day'}:{};
  const result=await call('/rest/v1/rpc/retrieve_v1','POST',{request:{version:VERSION,operation:name,filters}},session.token,'ielts_p05_api');
  await verify(session.token);
  if(result?.version!==VERSION||result.status!=='OK'||result.operation!==name||!Number.isInteger(result.revision)||result.revision<0||result.timezone!=='Asia/Ho_Chi_Minh'||!Array.isArray(result.records)||result.records.length!==result.returned_count||result.records.length>50)throw new Error('NATIVE_RESULT_REJECTED');
  if(name==='get_my_profile'&&(result.records.length!==1||result.records[0].revision!==result.revision||result.records[0].timezone!==result.timezone))throw new Error('NATIVE_PROFILE_REJECTED');
  if(name==='get_progress_summary'&&(result.filters?.from!==from||result.filters?.to!==to||result.filters?.grain!=='day'||!result.meta?.current_state||result.has_more))throw new Error('NATIVE_SUMMARY_REJECTED');
  return {source:'supabase_p05',pilot:true,...result};
 }
 async function readContext(session,args){
  if(!validContextArgs(args))throw new Error('NATIVE_CONTEXT_SCOPE_DENIED');
  const before=await verify(session.token);
  if(before.session!==session.session||before.exp!==session.exp)throw new Error('NATIVE_SESSION_CHANGED');
  const result=await call('/rest/v1/rpc/get_learning_context_v1','POST',{request:args},session.token,'ielts_p05_api');
  const after=await verify(session.token);
  if(after.session!==session.session||after.exp!==session.exp||!validContextResult(result,args))throw new Error('NATIVE_CONTEXT_RESULT_REJECTED');
  return result;
 }
 return {login,logout,read,readContext,verify,refresh};
}

// Refresh only expired native JWTs; never substitute a different session for a pending save.
export function renewableNative({store,refresh,clock=()=>Math.floor(Date.now()/1000)}){
 const pending=new Map();
 return async id=>{
  const existing=pending.get(id);if(existing)return existing;
  const task=(async()=>{
   const n=await store.find(id),now=clock();
   if(!n||n.grantId!==id)return null;
   if(n.exp>now)return n;
   if(!Number.isSafeInteger(n.validUntil)||n.validUntil<=now||!n.refreshToken)return null;
   const next=await refresh(n);
   if(next.session!==n.session||next.exp<=clock()||next.exp<=n.exp||!next.refreshToken)throw new Error('NATIVE_REFRESH_BINDING_CHANGED');
   const ttl=n.validUntil-clock();if(ttl<1)return null;
   const updated={...n,...next,grantId:id,validUntil:n.validUntil};
   await store.upsert(id,updated,ttl);
   return updated;
  })();
  pending.set(id,task);
  try{return await task;}finally{if(pending.get(id)===task)pending.delete(id);}
 };
}
