import http from 'node:http';
import { createHash, createHmac, generateKeyPairSync, randomBytes, timingSafeEqual } from 'node:crypto';
import Provider, { errors } from 'oidc-provider';
import {createPersistentAdapter} from './oidc-adapter.mjs';
import {createReadMcp,createGrantVerifier} from './mcp-read.mjs';
import {nativeReader,renewableNative,OWNER} from './native-read.mjs';
import {createNativePreflight,runWorker} from './native-preflight.mjs';
import {recoveryRead} from './recovery-read.mjs';
import {createPilotSave} from './pilot-save.mjs';
import {createStudySave} from './study-save.mjs';

const HOST='0.0.0.0',HTTPS=true;
const PORT=Number(process.env.PORT??'10000');
const ISSUER=process.env.IELTS_CLOUD_ORIGIN;
if(!Number.isInteger(PORT)||PORT<1||PORT>65535||!/^https:\/\/[a-z0-9-]+\.onrender\.com$/.test(ISSUER||''))throw new Error('CLOUD_ORIGIN_REQUIRED');
const ISSUER_HOST=new URL(ISSUER).host, RESOURCE=ISSUER+'/mcp';
const CLIENT='ielts-chatgpt-web-pilot', CALLBACK=process.env.IELTS_CHATGPT_CALLBACK;
if(!/^https:\/\/chatgpt\.com\/(?:connector\/oauth\/[A-Za-z0-9_-]+|connector_platform_oauth_redirect)$/.test(CALLBACK||''))throw new Error('EXACT_CALLBACK_REQUIRED');
const SUBJECT=OWNER;
const PILOT_LOGIN_TTL=10*365*86400; // isolated synthetic candidate only
const storageKey=process.env.IELTS_OIDC_STORAGE_KEY;
const Adapter=createPersistentAdapter({key:storageKey,dsn:process.env.IELTS_OIDC_PG_DSN});
const keyStore=new Adapter('IssuerKey'), nativeStore=new Adapter('NativeSession');
console.log('CLOUD_OAUTH_STORAGE_CONNECTING');
const keyRecord=await keyStore.find('issuer-rsa-v1');
let signingKey=keyRecord?.jwk;
if(!signingKey){
 const {privateKey}=generateKeyPairSync('rsa',{modulusLength:2048});
 signingKey={...privateKey.export({format:'jwk'}),alg:'RS256',use:'sig',kid:randomBytes(16).toString('hex')};
 await keyStore.upsert('issuer-rsa-v1',{jwk:signingKey},PILOT_LOGIN_TTL);
}
console.log('CLOUD_OAUTH_STORAGE_READY');
const auth=nativeReader(process.env.IELTS_HOSTED_KEY);
const hash=value=>createHash('sha256').update(value).digest();
const csrfKey=createHmac('sha256',Buffer.from(storageKey,'hex')).update('cloud-csrf-v1').digest();
const cookieKey=createHmac('sha256',Buffer.from(storageKey,'hex')).update('cloud-cookie-v1').digest('hex');
const csrf=(uid,prompt)=>createHmac('sha256',csrfKey).update(uid+':'+prompt).digest('hex');
const exact=(a,b)=>typeof a==='string'&&typeof b==='string'&&timingSafeEqual(hash(a),hash(b));
const resourceMatches=value=>value===RESOURCE||(Array.isArray(value)&&value.length===1&&value[0]===RESOURCE);
console.log('CLOUD_OAUTH_PROVIDER_INITIALIZING');
const provider = new Provider(ISSUER, {
  adapter: Adapter,
  clients: [{
    client_id: CLIENT, client_name: 'IELTS cloud pilot',
    application_type: 'web', redirect_uris: [CALLBACK],
    response_types: ['code'], grant_types: ['authorization_code', 'refresh_token'],
    token_endpoint_auth_method: 'none',
  }],
  jwks: { keys: [signingKey] },
  cookies: { keys: [cookieKey],
    short: { secure: HTTPS, httpOnly: true, sameSite: 'lax', signed: true },
    long: { secure: HTTPS, httpOnly: true, sameSite: 'lax', signed: true } },
  responseTypes: ['code'],
  allowOmittingSingleRegisteredRedirectUri: false,
  pkce: { required: () => true },
  scopes: ['openid', 'offline_access'],
  // Synthetic candidate usability: keep consent checks separate from login lifetime.
  ttl: { AccessToken: PILOT_LOGIN_TTL, AuthorizationCode: 60, Interaction: 600, RefreshToken: PILOT_LOGIN_TTL, Session: PILOT_LOGIN_TTL, Grant: PILOT_LOGIN_TTL },
  features: {
    devInteractions: { enabled: false },
    registration: { enabled: false },
    userinfo: { enabled: false },
    revocation: { enabled: true },
    resourceIndicators: {
      enabled: true,
      async defaultResource() { throw new errors.InvalidTarget('explicit resource required'); },
      async getResourceServerInfo(_ctx, indicator, client) {
        if (indicator !== RESOURCE || client.clientId !== CLIENT) throw new errors.InvalidTarget();
        return { scope: 'learner:read', audience: RESOURCE, accessTokenTTL: PILOT_LOGIN_TTL, accessTokenFormat: 'opaque' };
      },
      async useGrantedResource() { return false; },
    },
  },
  interactions: { url: (_ctx, interaction) => '/interaction/' + interaction.uid },
  async findAccount(_ctx, sub) {
    if (sub !== SUBJECT) return undefined;
    return { accountId: SUBJECT, async claims() { return { sub: SUBJECT }; } };
  },
});
provider.proxy = HTTPS;
// Fixed diagnostic labels only; never print OAuth context, output, cookies or tokens.
provider.on('authorization.success', () => console.log('PILOT_OAUTH authorization_response_generated'));
provider.on('grant.success', () => console.log('PILOT_OAUTH token_grant_success'));

// Strict local authorization policy in addition to library validation. No request-object/PAR
// or other routes accepted as alternate ways to submit authorization parameters.
const callback = provider.callback();
let failures = 0;
let blockedUntil = 0;
let requestWindow = Date.now();
let requests = 0;
function headers(res) {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Referrer-Policy', 'no-referrer');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Frame-Options', 'DENY');
  res.setHeader('Content-Security-Policy', "default-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");
}
function json(res, status, value) {
  headers(res);
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(value));
}
function html(res, body) {
  headers(res);
  // HTML form navigation must preserve the same-origin POST Origin header.
  // No cross-origin Referer is sent. Keep strict Origin and CSRF checks.
  res.setHeader('Referrer-Policy', 'same-origin');
  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
  res.end('<!doctype html><meta charset="utf-8"><title>IELTS cloud read pilot</title><h1>IELTS cloud read pilot</h1>' + body);
}
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
}
async function form(req) {
  if (req.headers.origin !== ISSUER) {
    console.warn('PILOT_INTERACTION_REJECT', req.headers.origin === 'null' ? 'origin_null' : !req.headers.origin ? 'origin_missing' : 'origin_mismatch');
    throw new Error('bad form');
  }
  if (!/^application\/x-www-form-urlencoded(?:;|$)/i.test(req.headers['content-type'] || '')) {
    console.warn('PILOT_INTERACTION_REJECT content_type');
    throw new Error('bad form');
  }
  const parts = []; let size = 0;
  for await (const part of req) {
    size += part.length;
    if (size > 4096) throw new Error('form too large');
    parts.push(part);
  }
  const fields = new URLSearchParams(Buffer.concat(parts).toString('utf8'));
  for (const name of new Set(fields.keys())) if (fields.getAll(name).length !== 1) throw new Error('duplicate form field');
  return fields;
}
async function interaction(req, res, url, match) {
  let details;
  try { details = await provider.interactionDetails(req, res); }
  catch (err) {
    const description = err?.error_description;
    const known = {
      'interaction session id cookie not found': 'cookie_missing',
      'interaction session not found': 'interaction_missing_or_consumed',
      'session not found': 'session_missing',
      'session principal changed': 'session_principal_changed',
    };
    const reason = Object.hasOwn(known, description) ? known[description] : 'other';
    console.warn('PILOT_INTERACTION_REJECT interaction_state ' + reason);
    // No replay, no cached code, no new grant. Start a fresh flow from ChatGPT.
    return json(res,409,{error:'interaction_unavailable',action:'return_to_chatgpt_and_check_connection_or_start_fresh'});
  }
  const { uid, prompt, params } = details;
  if (uid !== match[1] || params.client_id !== CLIENT || !resourceMatches(params.resource)) {
    console.warn('PILOT_INTERACTION_REJECT interaction_binding');
    throw new Error('invalid interaction');
  }
  if (!['login','consent'].includes(prompt.name)) throw new Error('unsupported prompt');
  const token = csrf(uid, prompt.name);
  const action = '/interaction/' + encodeURIComponent(uid);
  if (req.method === 'GET' && !match[2]) {
    const hidden = '<input type="hidden" name="csrf" value="' + token + '">';
    if (prompt.name === 'login') return html(res, '<p>Use the existing synthetic Supabase account password (pilot-learner@example.com). Never enter your ChatGPT or real account password.</p><form method="post" action="' + action + '/login">' + hidden + '<label>Pilot password <input type="password" name="password" required></label><button>Sign in</button></form>');
    if (details.session?.accountId !== SUBJECT) throw new Error('unexpected subject');
    return html(res, '<p>Client: ' + escapeHtml(CLIENT) + '</p><p>Resource: ' + escapeHtml(RESOURCE) + '</p><p>Requested scopes: ' + escapeHtml(params.scope || '') + '</p><p>' + 'Read-only access to your isolated Supabase pilot. Confirm using the synthetic account password again.' + '</p><form method="post" action="' + action + '/consent">' + hidden + '<label>Pilot password <input type="password" name="password"></label><button name="decision" value="approve">Approve</button> <button name="decision" value="deny">Deny</button></form>');
  }
  if (req.method !== 'POST' || match[2] !== prompt.name) return json(res, 405, {error:'method_not_allowed'});
  const data = await form(req);
  if (!exact(data.get('csrf'), token)) {
    console.warn('PILOT_INTERACTION_REJECT csrf');
    return json(res, 403, {error:'invalid_interaction'});
  }
  if (prompt.name === 'login') {
    if (Date.now() < blockedUntil) return json(res, 429, {error:'try_later'});
    try {const session=await auth.login(data.get('password'));await auth.logout(session.token);}catch{if(++failures>=5){blockedUntil=Date.now()+60000;failures=0;}return json(res,403,{error:'invalid_pilot_password'});}
    failures=0;
    return provider.interactionFinished(req, res, {login:{accountId:SUBJECT}}, {mergeWithLastSubmission:false});
  }
  if (details.session?.accountId !== SUBJECT) throw new Error('unexpected subject');
  if (data.get('decision') === 'deny') return provider.interactionFinished(req, res, {error:'access_denied',error_description:'Learner declined'}, {mergeWithLastSubmission:false});
  if (data.get('decision') !== 'approve') return json(res, 400, {error:'explicit_decision_required'});
  if(Date.now()<blockedUntil)return json(res,429,{error:'try_later'});
  let native;
  try{native=await auth.login(data.get('password'));}catch{if(++failures>=5){blockedUntil=Date.now()+60000;failures=0;}return json(res,403,{error:'invalid_pilot_password'});}
  failures=0;
  const d = prompt.details;
  const grant = details.grantId ? await provider.Grant.find(details.grantId) : new provider.Grant({accountId:SUBJECT,clientId:CLIENT});
  if (!grant) throw new Error('missing grant');
  if (d.missingOIDCScope) grant.addOIDCScope(d.missingOIDCScope.join(' '));
  if (d.missingOIDCClaims) grant.addOIDCClaims(d.missingOIDCClaims);
  for (const [indicator, scopes] of Object.entries(d.missingResourceScopes || {})) {
    if (indicator !== RESOURCE || scopes.some(s => s !== 'learner:read')) throw new Error('unexpected resource scope');
    grant.addResourceScope(indicator, scopes.join(' '));
  }
  const grantId = await grant.save();
  const now=Math.floor(Date.now()/1000);
  if(native.exp-now<60)throw new Error('NATIVE_SESSION_TOO_SHORT');
  await nativeStore.upsert(grantId,{...native,grantId,validUntil:now+PILOT_LOGIN_TTL},PILOT_LOGIN_TTL);
  await provider.interactionFinished(req, res, {consent:{grantId}}, {mergeWithLastSubmission:true});
  console.log('PILOT_OAUTH consent_response_generated');
}


const verifyGrant=createGrantVerifier({provider,resource:RESOURCE,client:CLIENT,owner:SUBJECT});
const getNative=id=>nativeStore.find(id);
const renewNative=renewableNative({store:nativeStore,refresh:auth.refresh});
async function verify(token){
 const grant=await verifyGrant(token);if(!grant)return null;
 let native;
 try{native=await renewNative(grant.grantId);}catch{return null;}
 if(!native||native.grantId!==grant.grantId||native.exp*1000<=Date.now())return null;
 try{
  const binding=await auth.verify(native.token);
  if(binding.session!==native.session||binding.exp!==native.exp)return null;
 }catch{return null;}
 const latest=await verifyGrant(token);
 return latest?.grantId===grant.grantId?grant:null;
}
const preflight=createNativePreflight({verify,getNative,owner:SUBJECT,client:CLIENT,resource:RESOURCE});
const pilotSave=process.env.IELTS_ENABLE_DSE_SAVE==='1'&&process.env.IELTS_ENABLE_DSE_PREFLIGHT==='1'
 ?createPilotSave({tickets:new Adapter('DseTicket'),proposals:new Adapter('DseProposal'),
   locks:new Adapter('DseCapture'),verify,preflight,getNative,run:runWorker})
 :null;
const studySave=pilotSave&&process.env.IELTS_ENABLE_STUDY_SAVE==='1'?createStudySave({tickets:new Adapter('StudyTicket'),decisions:new Adapter('StudyDecision'),exercises:new Adapter('StudyExercise'),verify,getNative,run:runWorker}):null;
const contextRead=process.env.IELTS_ENABLE_SCOPED_CONTEXT==='1'?async(grant,args)=>{
 const native=await getNative(grant.grantId);
 if(!native||native.grantId!==grant.grantId)throw Error('NATIVE_GRANT_DENIED');
 return auth.readContext(native,args);
}:undefined;
const mcp=createReadMcp({contextRead,studySave:studySave?.tool,origin:ISSUER,issuer:ISSUER,verify,pilotSave:pilotSave?.tool,recoveryRead:pilotSave?async(grant,name)=>{
 const native=await getNative(grant.grantId);
 if(!native||native.grantId!==grant.grantId)throw Error('NATIVE_GRANT_DENIED');
 const state=await recoveryRead(native,name);
 if(name!=='resume_learning'||!studySave||state.status!=='OK'||!state.checkpoint?.session_id)return state;
 try{
  const result=await runWorker({token:native.token,session:native.session,exp:native.exp},'study_recovery',{});
  if(result?.write_performed!==false||result.revision!==state.revision||
      result.session_id!==state.checkpoint.session_id||
      !['SAVE_VERIFIED','PENDING','EXPIRED','FAILED','UNCERTAIN','NO_REGISTERED_SAVE'].includes(result.save_state))
   throw Error('CLOUD_RECOVERY_SNAPSHOT_MISMATCH');
  return {...state,save_state:result.save_state,receipts:result.receipts,
    latest_save:result.latest_save??null,recovery_code:result.code??null,
    recovery_limitations:['REGISTERED_MANIFESTS_ONLY','UNREGISTERED_CONFIRMATIONS_NOT_DISCOVERABLE']};
 }catch{
  return {...state,status:'PARTIAL',save_state:'UNCERTAIN',
    limitations:{...state.limitations,save_recovery:'VERIFY_BEFORE_RETRY'}};
 }
}:undefined,read:async(grant,name)=>{
 const native=await getNative(grant.grantId);
 if(!native||native.grantId!==grant.grantId)throw new Error('NATIVE_GRANT_DENIED');
 return auth.read(native,name);
}});
const server=http.createServer({maxHeaderSize:16384,requestTimeout:30000,headersTimeout:10000},async(req,res)=>{
 try{
  if(req.url==='/'||req.url==='/healthz'){
   if(req.method!=='GET')return json(res,405,{error:'method_not_allowed'});
   return json(res,200,{status:'ok',component:'ielts-cloud-runtime',mcp_ready:true,learner_read:true,learner_write:!!pilotSave,study_save:!!studySave,pilot:true});
  }
  if(req.headers.host!==ISSUER_HOST||req.headers['x-forwarded-proto']!=='https')return json(res,400,{error:'https_origin_required'});
  for(const name of Object.keys(req.headers))if(name==='forwarded'||name.startsWith('x-forwarded-'))delete req.headers[name];
  req.headers['x-forwarded-proto']='https';req.headers['x-forwarded-host']=ISSUER_HOST;
  if(Date.now()-requestWindow>=60000){requestWindow=Date.now();requests=0;}
  if(++requests>180)return json(res,429,{error:'pilot_rate_limit'});
  headers(res);res.setHeader('Strict-Transport-Security','max-age=300');
  const url=new URL(req.url,ISSUER);if(url.origin!==ISSUER)return json(res,400,{error:'origin_denied'});
  if(url.pathname==='/mcp'||url.pathname.startsWith('/.well-known/oauth-protected-resource'))return await mcp(req,res);
  const match=/^\/interaction\/([A-Za-z0-9_-]+)(?:\/(login|consent))?$/.exec(url.pathname);
  if(match)return await interaction(req,res,url,match);
  if(url.pathname==='/auth'){
   if(req.method!=='GET')return json(res,405,{error:'method_not_allowed'});
   if(url.searchParams.getAll('resource').length!==1||url.searchParams.get('resource')!==RESOURCE)return json(res,400,{error:'invalid_target'});
   if(url.searchParams.getAll('code_challenge_method').length!==1||url.searchParams.get('code_challenge_method')!=='S256'||!url.searchParams.get('code_challenge')||url.searchParams.has('request')||url.searchParams.has('request_uri'))return json(res,400,{error:'invalid_request'});
  }
  return callback(req,res);
 }catch{if(!res.headersSent)json(res,400,{error:'cloud_request_rejected'});else if(!res.writableEnded)res.end();}
});
server.listen(PORT,HOST,()=>console.log(pilotSave?'CLOUD_DSE_SYNTHETIC_CANDIDATE_READY':'CLOUD_AUTHENTICATED_READ_PILOT_READY; WRITE_DISABLED'));
for(const signal of ['SIGTERM','SIGINT'])process.once(signal,()=>server.close(()=>process.exit(0)));
