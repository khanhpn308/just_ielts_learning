// Private browser capture and execution. The model gets a link and bounded status.
import {createHash,createHmac} from 'node:crypto';

const slot='continuation-revision-2';
const unavailable={status:'PENDING',code:'VERIFY_BEFORE_RETRY'};

export function createPilotSave({origin,key,tickets,proposals,locks,verify,preflight,getNative,
                                 authenticate,run,html,json,form,escapeHtml,clock=Date.now}){
 const sign=value=>createHmac('sha256',Buffer.from(key,'hex')).update('pilot-save-v1:'+value).digest('hex');
 const ttl=ticket=>Math.min(900,Math.floor((ticket.exp*1000-clock())/1000));
 const ticketId=grant=>sign(grant.grantId);
 async function current(ticket){
  const grant=await verify(ticket.bearer);
  if(!grant||grant.grantId!==ticket.grantId||ttl(ticket)<1)throw new Error('PILOT_LINK_EXPIRED');
  const native=await getNative(grant.grantId);
  if(!native||native.grantId!==grant.grantId||native.session!==ticket.session||native.exp!==ticket.exp
      ||createHash('sha256').update(native.token).digest('hex')!==ticket.binding)throw new Error('PILOT_LINK_CHANGED');
  return {token:native.token,session:native.session,exp:native.exp};
 }

 async function tool(grant,bearer,name){
  const id=ticketId(grant);
  const prior=await tickets.find(id);
  if(name==='get_pilot_save_status'){
   const proposal=await proposals.find(slot);
   if(!proposal)return {status:'PENDING',code:'NO_REVIEW_REQUEST'};
   const auth=await getNative(grant.grantId);
   if(!auth||auth.grantId!==grant.grantId)return unavailable;
   return result(await run({token:auth.token,session:auth.session,exp:auth.exp},'status',proposal.document));
  }
  const qualification=await preflight(bearer);
  console.log('CLOUD_DSE_NATIVE_PREFLIGHT_OK');
  if(qualification.revision!==2)return {status:'PENDING',code:'PILOT_BASELINE_CHANGED',revision:qualification.revision};
  const native=await getNative(grant.grantId);
  if(!native||native.grantId!==grant.grantId)throw new Error('PILOT_LINK_DENIED');
  const ticket={grantId:grant.grantId,bearer,session:native.session,exp:native.exp,
                binding:createHash('sha256').update(native.token).digest('hex')};
  // A renewed MCP bearer can open the same review while its exact native binding is live.
  if(prior&&(prior.session!==ticket.session||prior.exp!==ticket.exp||prior.binding!==ticket.binding))
   throw new Error('PILOT_LINK_CHANGED');
  // The worker requires an explicit payload key; JSON omits undefined values.
  const item=await run(await current(ticket),'display',null);
  if(typeof item?.expression!=='string'||typeof item?.meaning_vi!=='string')throw new Error('PILOT_DISPLAY_DENIED');
  await tickets.upsert(id,{...ticket,item},ttl(ticket));
  return {status:'PRIVATE_REVIEW_REQUIRED',url:origin+'/pilot-save/'+id,revision:qualification.revision};
 }

 function result(state){
  if(state?.status==='SAVE_VERIFIED'&&state.revision===3&&Array.isArray(state.receipts)
      &&state.receipts.length===1&&state.receipts[0].committed_revision===3){
   return {status:'SAVE_VERIFIED',revision:3,reference:state.reference,receipts:state.receipts};
  }
  return unavailable;
 }

 async function page(req,res,id){
  const ticket=await tickets.find(id);
  if(!ticket||ticketId(ticket)!==id)return json(res,404,{status:'PENDING',code:'PILOT_LINK_EXPIRED'});
  const native=await current(ticket);
  const path='/pilot-save/'+id;
  const csrf=sign('form:'+id);
  const submit=(op,label,extra='')=>
   '<form method="post" action="'+path+'"><input type="hidden" name="csrf" value="'+csrf+'">'+extra+
   '<label>Synthetic pilot password <input type="password" name="password" required></label> '+
   '<button name="action" value="'+op+'">'+label+'</button></form>';
  const stored=await proposals.find(slot);
  const proposal=stored?.link===id?stored:null;
  function show(doc){
   return '<h2>Independent approval request</h2><p>Copy this entire JSON document to the independent operator through your private channel.</p>'+
    '<pre>'+escapeHtml(JSON.stringify(doc,null,2))+'</pre>'+
    '<p>After the operator stores approval, request execution using this page.</p>'+
    submit('finish','Check approval and save');
  }
  if(req.method==='GET'){
   if(proposal)return html(res,'<p>A review request already exists.</p>'+submit('review','Open the exact request'));
   return html(res,'<p>Review the existing synthetic item and acknowledge this re-encounter to prepare a save request.</p>'+
    '<p>'+escapeHtml(ticket.item.expression)+' · '+escapeHtml(ticket.item.meaning_vi)+'</p>'+
    submit('prepare','Acknowledge and prepare','<label><input type="checkbox" name="seen" value="yes" required>I reviewed this item</label> ')+
    '<p>Close this page to decline.</p>');
  }
  if(req.method!=='POST')return json(res,405,{error:'method_not_allowed'});
  const data=await form(req);
  const action=data.get('action');
  if(data.get('csrf')!==csrf||!['prepare','review','finish'].includes(action))
   return json(res,403,{error:'invalid_interaction'});
  if(action==='prepare'&&(proposal||data.get('seen')!=='yes'))return json(res,409,unavailable);
  if(action!=='prepare'&&!proposal)return json(res,409,unavailable);
  if(!await authenticate(data.get('password')))return json(res,403,{error:'pilot_authentication_required'});
  await current(ticket);
  if(action==='review')return html(res,show(proposal.document));
  if(action==='prepare'){
   // A single durable slot prevents a lost response or parallel browser from recapturing.
   await locks.upsert(slot,{pending:true},30*86400);
   await locks.consume(slot);
   const prepared=await run(native,'prepare',ticket.item);
   if(prepared?.status!=='REVIEW_REQUIRED')return json(res,409,unavailable);
   await current(ticket);
   // Keep the exact request for read-only reconciliation after OAuth expiry or revocation.
   await proposals.upsert(slot,{link:id,document:prepared.document},30*86400);
   return html(res,show(prepared.document));
  }
  const outcome=result(await run(native,'finish',proposal.document));
  await current(ticket);
  return html(res,'<pre>'+escapeHtml(JSON.stringify(outcome,null,2))+'</pre>'+
   (outcome.status==='PENDING' ? '<p>Check the exact request before retrying.</p>'+submit('review','Open the exact request') : ''));
 }
 return {tool,page};
}
