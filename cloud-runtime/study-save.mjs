// Private confirmation capability, never included in model-visible tool output.
import {randomUUID,randomBytes,createHash,timingSafeEqual} from 'node:crypto';
const hash=s=>createHash('sha256').update(s).digest('hex');
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const secret=/^[a-f0-9]{64}$/;
export const studyUri='ui://widget/study-save-v3.html';
const field={type:'string',pattern:uuid.source};
const auth=[{type:'oauth2',scopes:['learner:read']}];
const base={securitySchemes:auth,annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false},_meta:{securitySchemes:auth}};
const schema=properties=>({type:'object',properties,required:Object.keys(properties),additionalProperties:false});
export const studyTools=[
 {...base,name:'prepare_study_save',description:'Preview exact vocabulary/collocations actually studied. No save. Set has_unsupported_work true for any exercise/assessment/error records; never omit them or invent work.',inputSchema:schema({item_ids:{type:'array',items:{type:'string',pattern:'^(VOC|COL)-AUTH-[A-Z]+-[0-9]+$'},minItems:1,maxItems:30,uniqueItems:true},has_unsupported_work:{type:'boolean'}}),_meta:{...base._meta,ui:{resourceUri:studyUri},'openai/outputTemplate':studyUri}},
 {...base,name:'confirm_study_save',description:'Private widget action: approve or decline exact preview. Never model-callable.',inputSchema:schema({review_id:field,confirmation_token:{type:'string',pattern:secret.source},decision:{type:'string',enum:['approve','decline']}}),annotations:{...base.annotations,readOnlyHint:false},_meta:{...base._meta,ui:{visibility:['app']},'openai/widgetAccessible':true,'openai/visibility':'private'}},
 {...base,name:'get_study_save_status',description:'Read authoritative save status for a previously displayed review. Does not retry.',inputSchema:schema({review_id:field})}
];
const wrap=(data,meta)=>({structuredContent:data,content:[{type:'text',text:JSON.stringify(data)}],...(meta?{_meta:meta}:{})});
const pending=code=>wrap({status:'PENDING',code});
export function validStudyArgs(name,a){
 if(!a||typeof a!=='object'||Array.isArray(a))return false;
 const keys=Object.keys(a).sort().join(',');
 if(name==='prepare_study_save')return keys==='has_unsupported_work,item_ids'&&typeof a.has_unsupported_work==='boolean'&&Array.isArray(a.item_ids)&&a.item_ids.length>0&&a.item_ids.length<=30&&new Set(a.item_ids).size===a.item_ids.length&&a.item_ids.every(i=>typeof i==='string'&&/^(VOC|COL)-AUTH-[A-Z]+-[0-9]+$/.test(i));
 if(name==='get_study_save_status')return keys==='review_id'&&typeof a.review_id==='string'&&uuid.test(a.review_id);
 return name==='confirm_study_save'&&keys==='confirmation_token,decision,review_id'&&typeof a.review_id==='string'&&uuid.test(a.review_id)&&typeof a.confirmation_token==='string'&&secret.test(a.confirmation_token)&&['approve','decline'].includes(a.decision);
}
export function createStudySave({tickets,decisions,verify,getNative,run,clock=Date.now}){
 async function current(g,bearer){
  const v=await verify(bearer);
  if(!v||['owner','client','grantId','resource'].some(k=>v[k]!==g[k]))throw Error('STUDY_AUTH_CHANGED');
  const n=await getNative(g.grantId);
  if(!n||n.grantId!==g.grantId||n.exp*1000<=clock())throw Error('STUDY_NATIVE_EXPIRED');
  return {token:n.token,session:n.session,exp:n.exp};
 }
 async function tool(g,bearer,name,a){
  if(!validStudyArgs(name,a))return pending('STUDY_ARGUMENTS_INVALID');
  const n=await current(g,bearer);
  if(name==='prepare_study_save'){
   if(a.has_unsupported_work)return pending('EXERCISE_OR_ERROR_NOT_QUALIFIED');
   const id=randomUUID(),token=randomBytes(32).toString('hex');
   const result=await run(n,'study_preview',{review_id:id,item_ids:a.item_ids});
   if(result?.status!=='REVIEW_REQUIRED'||!result.draft||!Array.isArray(result.items)||result.items.length!==a.item_ids.length)return pending('STUDY_PREVIEW_UNAVAILABLE');
   const fresh=await current(g,bearer);
   if(fresh.session!==n.session)return pending('REOPEN_PREVIEW');
   const expiresAt=clock()+30*60000;
   await tickets.upsert(id,{grantId:g.grantId,owner:g.owner,draft:result.draft,secretHash:hash(token),sessionBinding:hash(n.session),expiresAt},30*86400);
   return wrap({status:'CONFIRM_SAVE_REQUIRED',review_id:id,items:result.items,revision:result.revision,expected_final_revision:result.expected_final_revision,expires_at:new Date(expiresAt).toISOString(),message:'Only the learner may confirm in the widget. Nothing has been saved.'},{confirmation_token:token,'openai/outputTemplate':studyUri});
  }
  const ticket=await tickets.find(a.review_id);
  if(!ticket||ticket.grantId!==g.grantId||ticket.owner!==g.owner)return pending('REVIEW_NOT_FOUND');
  const decision=await decisions.find(a.review_id);
  const status=async()=>decision?.decision==='decline'?wrap({status:'DECLINED',review_id:a.review_id}):wrap(await run(await current(g,bearer),'study_status',ticket.draft));
  if(name==='get_study_save_status'){if(!decision&&!ticket.consumed&&clock()>=ticket.expiresAt)return pending('REVIEW_EXPIRED');return status();}
  if(!timingSafeEqual(Buffer.from(hash(a.confirmation_token),'hex'),Buffer.from(ticket.secretHash,'hex'))){console.log('CLOUD_STUDY_CONFIRM_INVALID');return pending('CONFIRMATION_INVALID');}
  if(decision)return status();
  if(clock()>=ticket.expiresAt){console.log('CLOUD_STUDY_CONFIRM_EXPIRED');return pending('REVIEW_EXPIRED');}
  if(ticket.sessionBinding!==hash(n.session)){console.log('CLOUD_STUDY_CONFIRM_SESSION_CHANGED');return pending('REOPEN_PREVIEW');}
  // Consume is atomic; a crash between consumption and decision fails closed.
  try{await tickets.consume(a.review_id);}catch{return pending('DECISION_ALREADY_RECORDED_CHECK_STATUS');}
  await decisions.upsert(a.review_id,{grantId:g.grantId,owner:g.owner,decision:a.decision},30*86400);
  if(a.decision==='decline')return wrap({status:'DECLINED',review_id:a.review_id});
  const fresh=await current(g,bearer);
  if(hash(fresh.session)!==ticket.sessionBinding)return pending('VERIFY_BEFORE_RETRY');
  console.log('CLOUD_STUDY_CONFIRM_ACCEPTED');
  return wrap(await run(fresh,'study_confirm',ticket.draft));
 }
 return {tool};
}
