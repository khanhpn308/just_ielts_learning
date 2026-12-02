// Private confirmation capability, never included in model-visible tool output.
import {randomUUID,randomBytes,createHash,timingSafeEqual} from 'node:crypto';
const hash=s=>createHash('sha256').update(s).digest('hex');
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const secret=/^[a-f0-9]{64}$/;
export const studyUri='ui://widget/study-save-v5.html';
const field={type:'string',pattern:uuid.source};
const auth=[{type:'oauth2',scopes:['learner:read']}];
const base={securitySchemes:auth,annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false},_meta:{securitySchemes:auth}};
const schema=properties=>({type:'object',properties,required:Object.keys(properties),additionalProperties:false});
export const studyTools=[
 {...base,name:'open_study_exercise',description:'Open the pinned vocabulary recall exercise. No answers or learning writes. Learner enters the response directly in the widget.',inputSchema:schema({}),_meta:{...base._meta,ui:{resourceUri:studyUri},'openai/outputTemplate':studyUri}},
 {...base,name:'submit_study_exercise',description:'Private widget action: submit actual learner answer for bounded grading and prepare review. Never model-callable. No learning writes.',inputSchema:schema({exercise_id:field,exercise_token:{type:'string',pattern:secret.source},response:{type:'string',minLength:1,maxLength:120},mode:{type:'string',enum:['independent','assisted']}}),annotations:{...base.annotations,readOnlyHint:false},_meta:{...base._meta,ui:{visibility:['app']},'openai/widgetAccessible':true,'openai/visibility':'private','openai/outputTemplate':studyUri}},
 {...base,name:'prepare_study_save',description:'Preview exact vocabulary/collocations actually studied. No save. Set has_unsupported_work true for any exercise/assessment/error records; never omit them or invent work.',inputSchema:schema({item_ids:{type:'array',items:{type:'string',pattern:'^(VOC|COL)-AUTH-[A-Z]+-[0-9]+$'},minItems:1,maxItems:30,uniqueItems:true},has_unsupported_work:{type:'boolean'}}),_meta:{...base._meta,ui:{resourceUri:studyUri},'openai/outputTemplate':studyUri}},
 {...base,name:'confirm_study_save',description:'Private widget action: approve or decline exact preview. Never model-callable.',inputSchema:schema({review_id:field,confirmation_token:{type:'string',pattern:secret.source},decision:{type:'string',enum:['approve','decline']}}),annotations:{...base.annotations,readOnlyHint:false},_meta:{...base._meta,ui:{visibility:['app']},'openai/widgetAccessible':true,'openai/visibility':'private'}},
 {...base,name:'get_study_save_status',description:'Read authoritative save status for a previously displayed review. Does not retry.',inputSchema:schema({review_id:field})}
];
const wrap=(data,meta)=>({structuredContent:data,content:[{type:'text',text:JSON.stringify(data)}],...(meta?{_meta:meta}:{})});
const pending=code=>wrap({status:'PENDING',code});
export function validStudyArgs(name,a){
 if(!a||typeof a!=='object'||Array.isArray(a))return false;
 const keys=Object.keys(a).sort().join(',');
 if(name==='open_study_exercise')return keys==='';
 if(name==='submit_study_exercise')return keys==='exercise_id,exercise_token,mode,response'&&typeof a.exercise_id==='string'&&uuid.test(a.exercise_id)&&typeof a.exercise_token==='string'&&secret.test(a.exercise_token)&&typeof a.response==='string'&&a.response.trim().length>0&&a.response.length<=120&&['independent','assisted'].includes(a.mode);
 if(name==='prepare_study_save')return keys==='has_unsupported_work,item_ids'&&typeof a.has_unsupported_work==='boolean'&&Array.isArray(a.item_ids)&&a.item_ids.length>0&&a.item_ids.length<=30&&new Set(a.item_ids).size===a.item_ids.length&&a.item_ids.every(i=>typeof i==='string'&&/^(VOC|COL)-AUTH-[A-Z]+-[0-9]+$/.test(i));
 if(name==='get_study_save_status')return keys==='review_id'&&typeof a.review_id==='string'&&uuid.test(a.review_id);
 return name==='confirm_study_save'&&keys==='confirmation_token,decision,review_id'&&typeof a.review_id==='string'&&uuid.test(a.review_id)&&typeof a.confirmation_token==='string'&&secret.test(a.confirmation_token)&&['approve','decline'].includes(a.decision);
}
export function createStudySave({tickets,decisions,exercises,verify,getNative,run,clock=Date.now}){
 async function current(g,bearer){
  const v=await verify(bearer);
  if(!v||['owner','client','grantId','resource'].some(k=>v[k]!==g[k]))throw Error('STUDY_AUTH_CHANGED');
  const n=await getNative(g.grantId);
  if(!n||n.grantId!==g.grantId||n.exp*1000<=clock())throw Error('STUDY_NATIVE_EXPIRED');
  return {token:n.token,session:n.session,exp:n.exp};
 }
 // Recover the exact stored assessment draft after a widget remount.
 // The old locator is atomically rotated; no new observation or approval.
 async function recoverExercise(g,bearer,n,exerciseId=null){
  if(typeof tickets.recoverAssessment!=='function')return null;
  const id=randomUUID(),token=randomBytes(32).toString('hex');
  const result=await tickets.recoverAssessment(g.grantId,id,old=>{
   if(old.owner!==g.owner||old.grantId!==g.grantId||old.sessionBinding!==hash(n.session)||old.consumed)return null;
   const d=old.draft,records=d?.records;
   if(!Array.isArray(records)||![1,2].includes(records.length))return null;
   const rec=records[0],e=rec.event,o=rec.observation;
   if(e?.event_type!=='ITEM_ASSESSED'||e.source?.item_id!=='VOC-AUTH-EDU-001'||o?.activity_ref!=='EX-AUTH-VOC-EDU-01:3'||(exerciseId&&o.exercise_id!==exerciseId))return null;
   if(clock()>=old.expiresAt)return {expired:true};
   const revision=d.manifest?.initial_owner_revision,p=e.payload;
   if(!Number.isSafeInteger(revision)||e.expected_revision!==revision||!['recalled','assisted','failed'].includes(p?.outcome))return null;
   const items=[{item_id:e.source.item_id,expression:'cram',kind:'assessment',event_type:'ITEM_ASSESSED',outcome:p.outcome,assistance:p.assistance,submitted_answer:p.outcome==='failed'?'không nhớ':'cram'}];
   if(records.length===2){
    const er=records[1],ee=er.event,ep=ee?.payload;
    if(e.payload.outcome!=='failed'||ee?.event_type!=='ERROR_OBSERVED'||ee.expected_revision!==revision+1||ee.source?.item_id!==e.source.item_id||er.introduction_event_id!==rec.introduction_event_id||ep?.original_answer!=='cramming'||ep?.verified_correction!=='cram'||ep?.category!=='word_form')return null;
    items[0].submitted_answer=ep.original_answer;
    items.push({item_id:e.source.item_id,expression:'cram',kind:'error',event_type:'ERROR_OBSERVED',category:ep.category,original_answer:ep.original_answer,verified_correction:ep.verified_correction});
   }
   return {ticket:{...old,secretHash:hash(token)},output:{status:'CONFIRM_SAVE_REQUIRED',review_id:id,items,revision,expected_final_revision:revision+records.length,expires_at:new Date(old.expiresAt).toISOString(),message:'Existing assessment recovered. Confirm exact result; nothing has been saved.'}};
  });
  if(!result)return null;
  if(result.expired)return pending('EXERCISE_REVIEW_EXPIRED');
  const fresh=await current(g,bearer);
  if(fresh.session!==n.session)return pending('REOPEN_PREVIEW');
  return wrap(result.output,{confirmation_token:token,'openai/outputTemplate':studyUri});
 }
 async function tool(g,bearer,name,a){
  if(!validStudyArgs(name,a))return pending('STUDY_ARGUMENTS_INVALID');
  const n=await current(g,bearer);
  if(name==='open_study_exercise'){
   if(!exercises)return pending('EXERCISE_UNAVAILABLE');
   const recovered=await recoverExercise(g,bearer,n);if(recovered)return recovered;
   const result=await run(n,'exercise_open',{});
   if(result?.status!=='EXERCISE_READY'||typeof result.prompt!=='string'||!Number.isSafeInteger(result.revision))return pending(result?.code||'EXERCISE_UNAVAILABLE');
   const fresh=await current(g,bearer);
   if(fresh.session!==n.session)return pending('REOPEN_EXERCISE');
   const id=randomUUID(),token=randomBytes(32).toString('hex'),expiresAt=clock()+30*60000;
   await exercises.upsert(id,{grantId:g.grantId,owner:g.owner,secretHash:hash(token),sessionBinding:hash(n.session),revision:result.revision,expiresAt},1800);
   return wrap({status:'EXERCISE_READY',exercise_id:id,prompt:result.prompt,exercise_ref:result.exercise_ref,revision:result.revision,expires_at:new Date(expiresAt).toISOString(),write_performed:false},{exercise_token:token,'openai/outputTemplate':studyUri});
  }
  if(name==='submit_study_exercise'){
   if(!exercises)return pending('EXERCISE_UNAVAILABLE');
   const ticket=await exercises.find(a.exercise_id);
   if(!ticket||ticket.grantId!==g.grantId||ticket.owner!==g.owner||ticket.sessionBinding!==hash(n.session)||clock()>=ticket.expiresAt)return pending('EXERCISE_EXPIRED_OR_SCOPE_CHANGED');
   if(!timingSafeEqual(Buffer.from(hash(a.exercise_token),'hex'),Buffer.from(ticket.secretHash,'hex')))return pending('EXERCISE_TOKEN_INVALID');
   try{await exercises.consume(a.exercise_id);}catch{return await recoverExercise(g,bearer,n,a.exercise_id)??pending('EXERCISE_ALREADY_SUBMITTED');}
   const id=randomUUID(),token=randomBytes(32).toString('hex');
   const result=await run(n,'exercise_preview',{exercise_id:a.exercise_id,review_id:id,revision:ticket.revision,response:a.response,mode:a.mode});
   if(result?.status!=='REVIEW_REQUIRED'||!result.draft||!Array.isArray(result.items)||![1,2].includes(result.items.length)){
    return wrap({status:'PENDING',code:result?.code||'EXERCISE_PREVIEW_UNAVAILABLE',feedback:result?.feedback??null,write_performed:false});
   }
   const fresh=await current(g,bearer);
   if(fresh.session!==n.session)return pending('REOPEN_EXERCISE');
   const expiresAt=clock()+30*60000;
   await tickets.upsert(id,{grantId:g.grantId,owner:g.owner,draft:result.draft,secretHash:hash(token),sessionBinding:hash(n.session),expiresAt},30*86400);
   return wrap({status:'CONFIRM_SAVE_REQUIRED',review_id:id,items:result.items,revision:result.revision,expected_final_revision:result.expected_final_revision,expires_at:new Date(expiresAt).toISOString(),message:'Learner must confirm the exact assessed result. Nothing has been saved.'},{confirmation_token:token,'openai/outputTemplate':studyUri});
  }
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
