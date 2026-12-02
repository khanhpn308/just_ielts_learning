// Protected read-only MCP transport. The OAuth issuer and owner-bound P05
// reader must be supplied by trusted startup code; never by request arguments.
import {readFileSync} from 'node:fs';
import {studyTools,studyUri,validStudyArgs} from './study-save.mjs';
import {recoveryOperations} from './recovery-read.mjs';
import {contextSchema,validContextArgs,validContextResult} from './learning-context.mjs';
const versions = ['2025-03-26','2025-06-18','2025-11-25'];
const scope = 'learner:read';
const operations = Object.freeze({
  get_my_profile:'Read the authenticated learner profile.',
  get_progress_summary:'Read the authenticated learner progress summary.'
});
const tools = Object.entries(operations).map(([name,description])=>({
  name,description,inputSchema:{type:'object',properties:{},additionalProperties:false},
  annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false},
  securitySchemes:[{type:'oauth2',scopes:[scope]}],
  _meta:{securitySchemes:[{type:'oauth2',scopes:[scope]}]}
}));
function send(res,status,value,extra={}) {
  res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff',...extra});
  res.end(JSON.stringify(value));
}
function originOf(value) {
  const u = new URL(value);
  if (u.protocol!=='https:'||u.origin!==value||u.username||u.password) throw new Error('CLOUD_HTTPS_ORIGIN_REQUIRED');
  return value;
}
function exactResource(aud,resource) {return aud===resource||(Array.isArray(aud)&&aud.length===1&&aud[0]===resource);}
export function createGrantVerifier({provider,resource,client,owner}) {
  if(!provider?.AccessToken?.find||!provider?.Grant?.find||typeof client!=='string'||!client||typeof owner!=='string'||!owner) throw new Error('CLOUD_GRANT_CONFIG_REQUIRED');
  return async bearer=>{
    if(typeof bearer!=='string'||!/^[A-Za-z0-9_-]{16,512}$/.test(bearer))return null;
    const token=await provider.AccessToken.find(bearer);
    if(!token||token.isExpired!==false||token.accountId!==owner||token.clientId!==client||!exactResource(token.aud,resource)||!token.scopes?.has(scope)||typeof token.grantId!=='string'||!token.grantId)return null;
    const grant=await provider.Grant.find(token.grantId);
    if(!grant||grant.isExpired!==false||grant.accountId!==owner||grant.clientId!==client)return null;
    return Object.freeze({owner,client,grantId:token.grantId,resource});
  };
}
const saveOperations = Object.freeze({
  open_pilot_save:'Preview the synthetic pilot item in chat without saving. Ask the learner to confirm.',
  confirm_pilot_save:'Save the exact previewed item only after the learner explicitly confirms in chat.',
  get_pilot_save_status:'Check authoritative receipt status for the synthetic pilot save.'
});
export function createReadMcp({origin,issuer,verify,read,pilotSave,recoveryRead,studySave,contextRead}) {
  origin=originOf(origin); issuer=originOf(issuer);
  if(typeof verify!=='function'||typeof read!=='function')throw new Error('CLOUD_AUTHORIZED_READER_REQUIRED');
  const base=pilotSave?tools.concat(Object.entries(saveOperations).map(([name,description])=>({
    ...tools[0],name,description,inputSchema:name==='confirm_pilot_save'?{type:'object',properties:{review_id:{type:'string',pattern:'^[a-f0-9]{48}$'}},required:['review_id'],additionalProperties:false}:tools[0].inputSchema,annotations:{...tools[0].annotations,readOnlyHint:name!=='confirm_pilot_save'}
  }))):tools;
  const readTools=recoveryRead?base.concat(Object.entries(recoveryOperations).map(([name,description])=>({...tools[0],name,description}))):base;
  const withContext=contextRead?readTools.concat({...tools[0],name:'get_learning_context',description:'Read one scoped personal learning snapshot only for an explicitly requested progress, due review, history, error or saved resume intent. Do not call for ordinary lessons or static schedule.',inputSchema:contextSchema}):readTools;
  const available=studySave?withContext.concat(studyTools):withContext;
  const resource=origin+'/mcp';
  const metaPath='/.well-known/oauth-protected-resource/mcp';
  const challenge='Bearer resource_metadata="'+origin+metaPath+'", scope="'+scope+'"';
  return async(req,res)=>{
    if(req.url===metaPath||req.url==='/.well-known/oauth-protected-resource') {
      if(req.method!=='GET')return send(res,405,{error:'method_not_allowed'},{Allow:'GET'});
      return send(res,200,{resource,authorization_servers:[issuer],scopes_supported:[scope],bearer_methods_supported:['header']});
    }
    if(req.url!=='/mcp')return send(res,404,{error:'not_found'});
    if(req.headers.origin&&req.headers.origin!==origin)return send(res,403,{error:'origin_denied'},{Connection:'close'});
    if(req.method!=='POST')return send(res,405,{error:'method_not_allowed'},{Allow:'POST',Connection:'close'});
    if(!/^application\/json(?:;|$)/i.test(req.headers['content-type']||''))return send(res,415,{error:'json_required'},{Connection:'close'});
    let msg;
    try {
      const chunks=[];let size=0;
      for await(const chunk of req){size+=chunk.length;if(size>16384)return send(res,413,{error:'request_too_large'},{Connection:'close'});chunks.push(chunk);}
      msg=JSON.parse(Buffer.concat(chunks).toString('utf8'));
    }catch{return send(res,400,{jsonrpc:'2.0',id:null,error:{code:-32700,message:'Parse error'}});}
    if(!msg||typeof msg!=='object'||Array.isArray(msg)||msg.jsonrpc!=='2.0'||typeof msg.method!=='string')return send(res,400,{jsonrpc:'2.0',id:null,error:{code:-32600,message:'Invalid request'}});
    if(!Object.hasOwn(msg,'id')){
      if(['notifications/initialized','notifications/cancelled'].includes(msg.method)){res.writeHead(202);return res.end();}
      return send(res,400,{error:'invalid_notification'});
    }
    if(typeof msg.id!=='string'&&!Number.isSafeInteger(msg.id))return send(res,400,{error:'invalid_id'});
    const reply=result=>send(res,200,{jsonrpc:'2.0',id:msg.id,result});
    const fail=(code,message)=>send(res,200,{jsonrpc:'2.0',id:msg.id,error:{code,message}});
    if(msg.method==='initialize'){console.log('CLOUD_MCP_INITIALIZE');return reply({protocolVersion:versions.includes(msg.params?.protocolVersion)?msg.params.protocolVersion:'2025-06-18',capabilities:studySave?{tools:{},resources:{}}:{tools:{}},serverInfo:{name:'just-ielts-cloud-read',version:'0.1.0'}});}
    if(msg.method==='ping')return reply({});
    if(msg.method==='tools/list'){console.log('CLOUD_MCP_TOOLS_LIST');return reply({tools:available});}
    if(studySave&&msg.method==='resources/list')return reply({resources:[{uri:studyUri,name:'Study review',mimeType:'text/html+skybridge'}]});
    if(studySave&&msg.method==='resources/read'&&[studyUri,'ui://widget/study-save-v1.html','ui://widget/study-save-v2.html','ui://widget/study-save-v3.html','ui://widget/study-save-v4.html'].includes(msg.params?.uri)){console.log('CLOUD_STUDY_WIDGET_RESOURCE '+(msg.params.uri===studyUri?'V5':'LEGACY'));return reply({contents:[{uri:msg.params.uri,mimeType:'text/html+skybridge',text:readFileSync(new URL('./study-save.html',import.meta.url),'utf8'),_meta:{'openai/widgetCSP':{connect_domains:[],resource_domains:[]}}}]});}
    if(msg.method!=='tools/call')return fail(-32601,'Method not found');
    const name=msg.params?.name, args=msg.params?.arguments??{};
    const isStudy=!!studySave&&studyTools.some(t=>t.name===name);
    const isPilotSave=pilotSave&&Object.hasOwn(saveOperations,name);
    const isRecovery=!!recoveryRead&&Object.hasOwn(recoveryOperations,name);
    const isContext=!!contextRead&&name==='get_learning_context';
    if((!Object.hasOwn(operations,name)&&!isPilotSave&&!isRecovery&&!isStudy&&!isContext)||!args||typeof args!=='object'||Array.isArray(args))return fail(-32602,'Unknown tool or invalid arguments');
    if(isContext?!validContextArgs(args):isStudy?!validStudyArgs(name,args):name==='confirm_pilot_save'?(Object.keys(args).length!==1||typeof args.review_id!=='string'||! /^[a-f0-9]{48}$/.test(args.review_id)):Object.keys(args).length!==0)return fail(-32602,'Unknown tool or invalid arguments');
    // Discovery is static and public; tool execution always verifies OAuth.
    const authError=()=>reply({isError:true,content:[{type:'text',text:'Sign in again to read the pilot learner data.'}],_meta:{'mcp/www_authenticate':[challenge+', error="invalid_token", error_description="Authorize the IELTS pilot to read progress"']}});
    const match=/^Bearer ([A-Za-z0-9_-]{16,512})$/.exec(req.headers.authorization||'');
    if(!match){console.log('CLOUD_MCP_CALL_AUTH_REQUIRED');return authError();}
    let auth;
    try {auth=await verify(match[1]);}catch{return send(res,503,{error:'authorization_unavailable'},{Connection:'close'});}
    if(!auth||auth.resource!==resource){console.log('CLOUD_MCP_CALL_AUTH_DENIED');return authError();}
    try {
      const result=isContext?await contextRead(auth,args):isStudy?await studySave(auth,match[1],name,args):isPilotSave?await pilotSave(auth,match[1],name,args):isRecovery?await recoveryRead(auth,name):await read(auth,name);
      const current=await verify(match[1]);
      if(!current||['owner','client','grantId','resource'].some(k=>current[k]!==auth[k]))return authError();
      if(isContext){
        if(!validContextResult(result,args))throw Error('CLOUD_CONTEXT_RESULT_REJECTED');
        return reply({content:[{type:'text',text:JSON.stringify(result)}],structuredContent:result});
      }
      if(isStudy)return reply(result);
      if(isRecovery){
        if(result?.operation!==name||result?.source!=='supabase_p05'||result.write_performed!==false||!['OK','PARTIAL','UNAVAILABLE'].includes(result.status)||Buffer.byteLength(JSON.stringify(result))>131072)throw Error('CLOUD_RECOVERY_RESULT_REJECTED');
        return reply({content:[{type:'text',text:JSON.stringify(result)}],structuredContent:result});
      }
      if(isPilotSave)return reply({content:[{type:'text',text:JSON.stringify(result)}],structuredContent:result});
      if(result?.status!=='OK'||result.operation!==name||!Number.isSafeInteger(result.revision)||result.revision<0||!Array.isArray(result.records)||result.records.length>50)throw new Error('CLOUD_P05_RESULT_REJECTED');
      const encoded=JSON.stringify(result);
      if(Buffer.byteLength(encoded)>131072)throw new Error('CLOUD_P05_RESULT_TOO_LARGE');
      console.log('CLOUD_MCP_READ_OK '+name);
      return reply({content:[{type:'text',text:encoded}],structuredContent:result});
    }catch{return reply({isError:true,content:[{type:'text',text:isPilotSave
      ?'Pilot save status is unavailable. Check get_pilot_save_status before retrying.'
      :'Authorized learner read unavailable. No progress was retrieved.'}]});}
  };
}
