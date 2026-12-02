// Synthetic candidate: preview in chat; a separate write tool is the learner's confirmation.
import {createHash,randomBytes} from 'node:crypto';
const slot='continuation-revision-2';
const pending={status:'PENDING',code:'VERIFY_BEFORE_RETRY'};
const missing={status:'PENDING',code:'NO_REVIEW_REQUEST'};
const binding=n=>createHash('sha256').update(n.token).digest('hex');

export function createPilotSave({tickets,proposals,locks,verify,preflight,getNative,run,clock=Date.now}){
 async function current(grant,bearer){
  const g=await verify(bearer);
  if(!g||g.grantId!==grant.grantId)throw Error('PILOT_AUTH_CHANGED');
  const n=await getNative(g.grantId);
  if(!n||n.grantId!==g.grantId||n.exp*1000<=clock())throw Error('PILOT_AUTH_CHANGED');
  return {token:n.token,session:n.session,exp:n.exp};
 }
 function result(state){
  if(state?.status==='SAVE_VERIFIED'&&state.revision===3&&Array.isArray(state.receipts)
     &&state.receipts.length===1&&state.receipts[0].committed_revision===3)
   return {status:'SAVE_VERIFIED',revision:3,reference:state.reference,receipts:state.receipts};
  return pending;
 }
 function matches(ticket,n){return ticket.session===n.session&&ticket.exp===n.exp&&ticket.binding===binding(n);}
 async function tool(grant,bearer,name,args={}){
  const n=await current(grant,bearer);
  const stored=await proposals.find(slot);
  if(name==='get_pilot_save_status')return stored?result(await run(n,'status',stored.document)):missing;
  if(name==='open_pilot_save'){
   if(stored)return result(await run(n,'status',stored.document));
   if(await locks.find(slot))return pending;
   const q=await preflight(bearer);
   console.log('CLOUD_DSE_NATIVE_PREFLIGHT_OK');
   if(q.revision!==2)return {status:'PENDING',code:'PILOT_BASELINE_CHANGED',revision:q.revision};
   const currentNative=await current(grant,bearer);
   if(binding(currentNative)!==binding(n))return {status:'PENDING',code:'REOPEN_PREVIEW'};
   const item=await run(n,'display',null);
   if(typeof item?.expression!=='string'||typeof item?.meaning_vi!=='string')throw Error('PILOT_DISPLAY_DENIED');
   const id=randomBytes(24).toString('hex'),ttl=Math.min(600,Math.floor((n.exp*1000-clock())/1000));
   if(ttl<1)return {status:'PENDING',code:'REOPEN_PREVIEW'};
   await tickets.upsert(id,{grantId:grant.grantId,session:n.session,exp:n.exp,binding:binding(n),item},ttl);
   return {status:'CONFIRM_SAVE_REQUIRED',review_id:id,revision:2,event_type:'ITEM_REENCOUNTERED',item,
    message:'Show this item and ask the learner to confirm saving it in chat. Do not call confirm_pilot_save until the learner explicitly confirms.'};
  }
  if(name!=='confirm_pilot_save'||! /^[a-f0-9]{48}$/.test(args.review_id||''))throw Error('PILOT_CONFIRMATION_INVALID');
  // A completed retry returns the original receipt without capturing another event.
  if(stored){
   if(stored.reviewId!==args.review_id||stored.ownerGrant!==grant.grantId)return result(await run(n,'status',stored.document));
   const status=result(await run(n,'status',stored.document));
   if(status.status==='SAVE_VERIFIED')return status;
   if(!matches(stored,n))return pending;
   return result(await run(await current(grant,bearer),'confirmed_finish',stored.document));
  }
  const ticket=await tickets.find(args.review_id);
  if(!ticket||ticket.grantId!==grant.grantId||!matches(ticket,n))return {status:'PENDING',code:'REOPEN_PREVIEW'};
  if(await locks.find(slot))return pending;
  let stage='reserve';
  try{
   await locks.upsert(slot,{pending:true},30*86400);
   await locks.consume(slot);
   stage='capture';
   const prepared=await run(n,'prepare',ticket.item);
   if(prepared?.status!=='REVIEW_REQUIRED'){console.warn('DSE_CHAT_CAPTURE_PENDING');return pending;}
   stage='archive';
   const fresh=await current(grant,bearer);
   if(!matches(ticket,fresh))return pending;
   await proposals.upsert(slot,{reviewId:args.review_id,ownerGrant:grant.grantId,session:n.session,exp:n.exp,binding:binding(n),document:prepared.document},30*86400);
   stage='execute';
   return result(await run(fresh,'confirmed_finish',prepared.document));
  }catch{console.warn('DSE_CHAT_SAVE_FAILED_'+stage.toUpperCase());return pending;}
 }
 return {tool};
}
