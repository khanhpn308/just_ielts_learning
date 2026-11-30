// Operator-bound single synthetic learner; no credential or token persistence.
const ORIGIN = 'https://lltwknjrtxqmsosmjuwv.supabase.co';
export const OWNER = '6855d7d4-12b0-49db-a09c-f3f6b35a2d3d';
const EMAIL = 'pilot-learner@example.com';
const VERSION = 'selective-retrieval-v1';
export const OPERATIONS = Object.freeze(['get_my_profile','get_progress_summary']);
export async function openHostedSession({key,password}, request = fetch) {
  if (!/^sb_publishable_[A-Za-z0-9_-]+$/.test(key||'') || !password) throw new Error('PILOT_CREDENTIALS_REQUIRED');
  let token, claims, boundGrant, closed=false;
  async function call(path, method, body, bearer, profile) {
    const headers={apikey:key,Accept:'application/json'};
    if(bearer) headers.Authorization='Bearer '+bearer;
    if(body!==undefined) headers['Content-Type']='application/json';
    if(profile) headers['Content-Profile']='ielts_p05_api';
    const response=await request(ORIGIN+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),redirect:'error',signal:AbortSignal.timeout(12000)});
    if(!response.ok) throw new Error('HOSTED_HTTP_'+response.status);
    if(response.status===204) return null;
    const reader=response.body?.getReader();
    if(!reader) return null;
    const chunks=[];let size=0;
    try {
      for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>131072)throw new Error('HOSTED_RESPONSE_LIMIT');chunks.push(Buffer.from(value));}
      return size?JSON.parse(Buffer.concat(chunks).toString('utf8')):null;
    }finally{await reader.cancel().catch(()=>{});}
  }
  async function close(){
    if(closed)return;
    closed=true;boundGrant=undefined;
    const old=token;token=undefined;
    if(old)try{await call('/auth/v1/logout?scope=local','POST',undefined,old);console.log('PILOT_HOSTED local_logout_accepted');}catch{console.warn('PILOT_HOSTED logout_unconfirmed');}
  }
  try{
    const login=await call('/auth/v1/token?grant_type=password','POST',{email:EMAIL,password});
    password=undefined;
    token=login?.access_token;
    if(typeof token!=='string'||token.length>8192)throw new Error('HOSTED_TOKEN_MISSING');
    const user=await call('/auth/v1/user','GET',undefined,token);
    if(user?.id!==OWNER)throw new Error('HOSTED_OWNER_MISMATCH');
    claims=JSON.parse(Buffer.from(token.split('.')[1],'base64url').toString('utf8'));
    if(claims.sub!==OWNER||claims.iss!==ORIGIN+'/auth/v1'||claims.aud!=='authenticated'||claims.role!=='authenticated'||claims.is_anonymous!==false||Object.hasOwn(claims,'client_id')||!Number.isFinite(claims.exp)||claims.exp*1000<=Date.now()||!/^[0-9a-f-]{36}$/.test(claims.session_id||''))throw new Error('HOSTED_SESSION_CONTRACT');
    console.log('PILOT_HOSTED exact_supabase_identity_verified');
  }catch{await close();throw new Error('HOSTED_LOGIN_REJECTED');}
  function bind(grantId){
    if(closed||!token||claims.exp*1000<=Date.now()||boundGrant!==undefined||typeof grantId!=='string'||!grantId)throw new Error('HOSTED_BIND_DENIED');
    boundGrant=grantId;
    console.log('PILOT_HOSTED grant_bound_once');
  }
  async function read(grantId,operation){
    if(closed||!token||!boundGrant||boundGrant!==grantId||claims.exp*1000<=Date.now()||!OPERATIONS.includes(operation))throw new Error('HOSTED_READ_DENIED');
    const today=new Date(Date.now()+7*3600000).toISOString().slice(0,10);
    const tomorrow=new Date(Date.parse(today+'T00:00:00Z')+86400000).toISOString().slice(0,10);
    const from=new Date(Date.parse(today+'T00:00:00Z')-29*86400000).toISOString().slice(0,10);
    const filters=operation==='get_progress_summary'?{from,to:tomorrow,grain:'day'}:{};
    const requestDoc={version:VERSION,operation,filters};
    const result=await call('/rest/v1/rpc/retrieve_v1','POST',{request:requestDoc},token,true);
    if(closed||boundGrant!==grantId||claims.exp*1000<=Date.now()||result?.version!==VERSION||result.status!=='OK'||result.operation!==operation||!Number.isInteger(result.revision)||result.revision<0||result.timezone!=='Asia/Ho_Chi_Minh'||!Array.isArray(result.records)||result.records.length!==result.returned_count||result.records.length>50)throw new Error('HOSTED_RESULT_REJECTED');
    if(operation==='get_my_profile'&&(result.records.length!==1||result.records[0].revision!==result.revision||result.records[0].timezone!==result.timezone))throw new Error('HOSTED_PROFILE_REJECTED');
    if(operation==='get_progress_summary'&&(result.filters?.from!==from||result.filters?.to!==tomorrow||result.filters?.grain!=='day'||!result.meta?.current_state||result.has_more))throw new Error('HOSTED_SUMMARY_REJECTED');
    console.log('PILOT_HOSTED read_success '+operation);
    return {source:'supabase_p05',pilot:true,...result};
  }
  return Object.freeze({bind,read,close});
}
