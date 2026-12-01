// Workstream B: presentation only. Never grants save authority.
import {randomBytes, createHash} from 'node:crypto';
export const LEARNING_URI='ui://ielts/learning.html';
export const MIME='text/html;profile=mcp-app';
const readScope=[{type:'oauth2',scopes:['learner:read']}];
const empty={type:'object',properties:{},additionalProperties:false};
const linked={securitySchemes:readScope,ui:{resourceUri:LEARNING_URI,visibility:['model','app']}};
export const progressLink=tool=>({...tool,_meta:{...tool._meta,...linked}});
export const learningResources=[{uri:LEARNING_URI,name:'IELTS learning dashboard',mimeType:MIME}];
export const learningTools=[
 {name:'show_mock_learning',title:'IELTS mock learning dashboard',description:'Show fictional progress and a fictional save proposal. No database or actual consent.',inputSchema:{...empty,properties:{scenario:{enum:['success','retry']}}},annotations:{readOnlyHint:true,destructiveHint:false,openWorldHint:false},securitySchemes:readScope,_meta:linked},
 {name:'complete_mock_learning',title:'Simulate save outcome',description:'Simulate only, with no actual database persistence.',inputSchema:{type:'object',properties:{nonce:{type:'string',pattern:'^[a-f0-9]{64}$'},digest:{type:'string',pattern:'^[a-f0-9]{64}$'}},required:['nonce','digest'],additionalProperties:false},annotations:{readOnlyHint:false,destructiveHint:false,openWorldHint:false,idempotentHint:true},securitySchemes:readScope,_meta:{securitySchemes:readScope,ui:{visibility:['app']}}}
];
export function progressView(data){
 const count=x=>Number.isSafeInteger(x)&&x>=0?x:null;
 if(data?.version!=='selective-retrieval-v1'||data.status!=='OK'||data.operation!=='get_progress_summary'||!Array.isArray(data.records)||data.records.some(x=>!x||typeof x!=='object'||Array.isArray(x)))return null;
 const state=data.meta?.current_state||{};
 const daily=data.records.map(x=>({date:typeof x.bucket_start==='string'?x.bucket_start:null,newItems:count(x.introduced_items),reviews:count(x.assessment_events),errors:count(x.error_occurrences),opened:count(x.sessions_opened),closed:count(x.sessions_closed),practice:count(x.practice_attempts)}));
 const sum=key=>data.has_more===false&&daily.every(x=>x[key]!==null)?daily.reduce((a,x)=>a+x[key],0):null;
 return {scheduled:count(state.scheduled_items),due:count(state.due),overdue:count(state.overdue),newItems:sum('newItems'),reviews:sum('reviews'),errors:sum('errors'),opened:sum('opened'),closed:sum('closed'),practice:sum('practice'),units:count(state.units?.completed),topics:count(state.topics?.completed),mastery:Array.isArray(state.mastery)&&state.mastery.length===4?state.mastery.map(count):null,from:data.filters?.from??null,to:data.filters?.to??null,daily:daily.filter(x=>x.date!==null&&['newItems','reviews','errors','opened','closed','practice'].some(k=>x[k]>0)).reverse()};
}
export function previewView(preview){
 const m=preview?.manifest;
 if(m?.version!=='p06-4-manifest-v1'||!Array.isArray(m.batches)||!Array.isArray(m.required_event_ids)||!m.batches.every(b=>Array.isArray(b.document?.events)))return null;
 const events=m.batches.flatMap(b=>b.document.events);
 if(!events.length||events.some(e=>!e||typeof e.event_id!=='string'||typeof e.event_type!=='string'||typeof e.payload!=='object'||e.payload===null)||events.length!==m.required_event_ids.length||events.some((e,i)=>e.event_id!==m.required_event_ids[i])||new Set(m.required_event_ids).size!==events.length)return null;
 return {sessionStatus:m.session_status??null,operation:m.operation??null,newItems:events.filter(e=>e.event_type==='ITEM_INTRODUCED'),reviewed:events.filter(e=>e.event_type==='ITEM_REENCOUNTERED'||e.event_type==='ITEM_ASSESSED'),outcomes:events.filter(e=>e.event_type==='ITEM_ASSESSED'),errors:events.filter(e=>e.event_type==='ERROR_OBSERVED'),events,manifest:m};
}
// Adapter results are normalized by trusted host, not by the model or the UI.
// No real save adapter is installed here. Registration alone is never success.
export function outcomeView(result,expectedDigest,mode){
 if(result?.digest!==expectedDigest)return {phase:'failed',retry:false};
 if(mode==='mock'&&result.synthetic===true&&result.persisted===false){
  if(result.status==='MOCK_COMPLETED'&&result.receipt?.simulated===true)return {phase:'mock-completed',retry:false,receipt:result.receipt};
  if(result.status==='MOCK_RETRY'&&result.retryable===true)return {phase:'failed',retry:true};
 }
 if(mode==='real'&&result.synthetic===false&&result.persisted===true&&result.status==='VERIFIED_SAVE'&&result.receipt?.verified===true&&result.receipt?.manifest_digest===expectedDigest&&Array.isArray(result.receipt?.events)&&result.receipt.events.length>0)return {phase:'saved',retry:false,receipt:result.receipt};
 return {phase:'failed',retry:false};
}
export function createReviewController({mode,digest,submit,changed,classify=outcomeView}){
 let state={phase:'preview',retry:false};
 const set=value=>{state=value;changed?.(state);};
 return Object.freeze({
  state:()=>state,
  cancel(){if(state.phase==='preview'){set({phase:'cancelled',retry:false});return true;}return false;},
  async confirm(){if(state.phase!=='preview'&&!(state.phase==='failed'&&state.retry))return false;
   set({phase:'saving',retry:false});
   try{set(classify(await submit(),digest,mode));}catch{set({phase:'failed',retry:false});}return true;
  }
 });
}
function fixture(){
 const event=(id,event_type,payload)=>({event_id:id,event_type,payload});
 const events=[event('mock-intro','ITEM_INTRODUCED',{entry_key:'mock:resilient',term:'resilient'}),event('mock-review','ITEM_REENCOUNTERED',{entry_key:'mock:adapt'}),event('mock-assessment','ITEM_ASSESSED',{entry_key:'mock:adapt',outcome:'recalled'}),event('mock-error','ERROR_OBSERVED',{skill:'Writing',description:'Thiếu mạo từ (ví dụ giả lập)'}),event('mock-close','SESSION_CLOSED',{})];
 const manifest={version:'p06-4-manifest-v1',mode:'session_end',operation:'append_and_close',session_status:'active',required_event_ids:events.map(x=>x.event_id),batches:[{document:{events}}],pending:[],unfinished:{}};
 return {version:'selective-retrieval-v1',status:'OK',operation:'get_progress_summary',has_more:false,filters:{from:'2026-11-30',to:'2026-12-01'},meta:{current_state:{scheduled_items:3,due:1,overdue:0,mastery:[1,1,1,0],units:{completed:1},topics:{completed:0}}},records:[{bucket_start:'2026-11-30',introduced_items:2,assessment_events:1,error_occurrences:1,sessions_opened:1,sessions_closed:1,practice_attempts:0}],manifest};
}
const result=(status,extra={},meta)=>({content:[{type:'text',text:status+' — dữ liệu mô phỏng; không lưu database.'}],structuredContent:{status,synthetic:true,persisted:false,...extra},...(meta?{_meta:meta}:{})});
export function makeMockLearning({now=Date.now}={}){
 let pending;
 return Object.freeze({call(grant,name,args){
  const reject=()=>({...result('MOCK_REJECTED'),isError:true});
  if(typeof grant!=='string'||!grant||!args||typeof args!=='object'||Array.isArray(args))return reject();
  if(name==='show_mock_learning'){
   if(Object.keys(args).some(k=>k!=='scenario')||!['success','retry'].includes(args.scenario??'success'))return reject();
   const {manifest,...progress}=fixture();
   const digest=createHash('sha256').update(JSON.stringify(manifest)).digest('hex');
   const nonce=randomBytes(32).toString('hex');
   pending={grant,digest,nonce,expires:now()+120000,attempts:0,scenario:args.scenario??'success',manifest};
   return result('MOCK_PREVIEW',{progress,preview:{manifest}},{nonce,digest});
  }
  if(name!=='complete_mock_learning'||Object.keys(args).length!==2||!pending||pending.grant!==grant||pending.expires<=now()||pending.nonce!==args.nonce||pending.digest!==args.digest)return reject();
  const p=pending;
  if(p.scenario==='retry'&&p.attempts++===0)return result('MOCK_RETRY',{digest:p.digest,retryable:true});
  pending=undefined;
  return result('MOCK_COMPLETED',{digest:p.digest,receipt:{simulated:true,events:p.manifest.required_event_ids}});
 }});
}
function browserApp(progressView,previewView,outcomeView,createReviewController){
 'use strict';
 const host=window.parent, el=id=>document.getElementById(id), put=(id,s)=>{el(id).textContent=s;};
 const display=x=>x===null||x===undefined?'Chưa có dữ liệu':String(x);
 const append=(parent,tag,content)=>{const n=document.createElement(tag);n.textContent=content;parent.append(n);return n;};
 const stats=el('stats'), days=el('days'), review=el('review'), approve=el('approve'), cancel=el('cancel');
 let initialized=false,origin='*',controller=null,request=null,accepted=false;
 function post(message){host.postMessage({jsonrpc:'2.0',...message},origin);}
 function progress(data){
  const p=progressView(data);
  if(!p){put('progress-status','Không tải được tiến độ.');return;}
  put('progress-status',p.from&&p.to?'Khoảng thống kê: '+p.from+' đến trước '+p.to:'Tiến độ hiện có');
  for(const [label,value] of [['Mục có lịch ôn',p.scheduled],['Đến hạn ôn',p.due],['Quá hạn',p.overdue],['Mục mới (trong kỳ)',p.newItems],['Lượt đánh giá',p.reviews],['Lỗi đã ghi nhận',p.errors],['Buổi bắt đầu',p.opened],['Buổi hoàn thành',p.closed],['Bài luyện tập',p.practice],['Unit hoàn thành',p.units],['Chủ đề hoàn thành',p.topics]])append(stats,'li',label+': '+display(value));
  if(p.mastery)append(stats,'li','Mức thành thạo L0–L3: '+p.mastery.map(display).join(' / '));
  if(!p.daily.length)append(days,'li','Không có hoạt động ghi nhận trong các ngày được trả về.');
  for(const d of p.daily)append(days,'li',d.date+' — mục mới '+display(d.newItems)+', đánh giá '+display(d.reviews)+', lỗi '+display(d.errors)+', mở/đóng buổi '+display(d.opened)+'/'+display(d.closed));
  put('limitations','Danh sách từ, lỗi, từng buổi và điểm từng kỹ năng chưa được cung cấp qua interface này. Không suy ra band điểm.');
 }
 function renderState(s){
  const labels={preview:'Kiểm tra thay đổi trước khi xác nhận.',cancelled:'Đã hủy. Không gửi yêu cầu lưu.',saving:'Đang xử lý…',saved:'Đã lưu và xác minh.', 'mock-completed':'Mô phỏng thành công — KHÔNG lưu dữ liệu.',failed:s.retry?'Mô phỏng thất bại. Có thể thử lại.':'Không xác minh được kết quả. Không coi là đã lưu.'};
  put('status',labels[s.phase]);approve.disabled=!(s.phase==='preview'||s.phase==='failed'&&s.retry);cancel.disabled=s.phase!=='preview';approve.textContent=s.retry?'Thử lại':'Xác nhận mô phỏng';
  if(s.receipt){el('receipt').hidden=false;put('receipt',s.phase==='mock-completed'?'Biên nhận giả lập — '+s.receipt.events.length+' thay đổi mô phỏng, 0 thay đổi được lưu.':'Biên nhận đã xác minh — '+s.receipt.events.length+' sự kiện.');}
 }
 function accept(r){
  if(accepted||r?.isError){if(!accepted)put('progress-status','Không tải được dữ liệu.');return;}
  const d=r?.structuredContent;
  // Only a server tool-result from the private host may carry a verified
  // presentation. This is readback rendering, not authorization to save.
  if(d?.status==='VERIFIED_SAVE'){
   const digest=r._meta?.manifestDigest;
   if(typeof digest!=='string'||!(/^[a-f0-9]{64}$/).test(digest)
      ||outcomeView(d,digest,'real').phase!=='saved'
      ||!Number.isSafeInteger(d.revision)||d.revision<1
      ||new Set(d.receipt.events).size!==d.receipt.events.length
      ||!d.receipt.events.every(id=>typeof id==='string'&&/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(id))){
    put('progress-status','Không xác minh được biên nhận lưu.');return;
   }
   accepted=true;put('source','Supabase Cloud — biên nhận từ host đã xác minh');
   put('progress-status','Đã xác minh lưu xuống Supabase. Revision '+d.revision+'.');
   append(stats,'li','Sự kiện đã lưu: '+d.receipt.events.length);
   append(stats,'li','Database revision: '+d.revision);
   put('limitations','Đây là biên nhận của giao dịch, không phải tổng tiến độ học tập.');
   return;
  }
  if(d?.source==='supabase_p05'&&d.pilot===true&&progressView(d)){
   accepted=true;put('source','Dữ liệu Supabase thật — tài khoản kiểm thử, chỉ đọc');progress(d);return;
  }
  if(d?.status!=='MOCK_PREVIEW'||d.synthetic!==true||d.persisted!==false||!progressView(d.progress)||!previewView(d.preview)||!(/^[a-f0-9]{64}$/).test(r._meta?.nonce||'')||!(/^[a-f0-9]{64}$/).test(r._meta?.digest||''))return;
  accepted=true;put('source','Dữ liệu GIẢ LẬP — không lưu Supabase');progress(d.progress);
  const p=previewView(d.preview);review.hidden=false;
  put('session-status','Trạng thái phiên: '+(p.sessionStatus==='active'?'Đang học':display(p.sessionStatus))+' · Thao tác: '+(p.operation==='append_and_close'?'Lưu và kết thúc phiên':display(p.operation)));
  put('changes','Mục mới: '+p.newItems.length+' · Lượt đánh giá: '+p.outcomes.length+' · Lỗi: '+p.errors.length);
  const labels={ITEM_INTRODUCED:'Mục mới',ITEM_REENCOUNTERED:'Ôn lại',ITEM_ASSESSED:'Kết quả ôn',ERROR_OBSERVED:'Lỗi',SESSION_CLOSED:'Kết thúc phiên'};
  for(const e of p.events)append(el('events'),'li',(labels[e.event_type]||e.event_type)+': '+JSON.stringify(e.payload));
  put('manifest',JSON.stringify(p.manifest,null,2));
  const args={nonce:r._meta.nonce,digest:r._meta.digest};
  let id=10;
  controller=createReviewController({mode:'mock',digest:args.digest,changed:renderState,classify:outcomeView,submit:()=>new Promise((resolve,reject)=>{
   const rid=++id;request={rid,resolve,reject};
   post({id:rid,method:'tools/call',params:{name:'complete_mock_learning',arguments:args}});
   setTimeout(()=>{if(request?.rid===rid){request=null;reject(new Error('timeout'));}},12000);
  })});renderState(controller.state());
 }
 window.addEventListener('message',event=>{
  if(event.source!==host||event.data?.jsonrpc!=='2.0'||(initialized&&origin!=='*'&&event.origin!==origin))return;
  const m=event.data;
  if(!initialized&&m.id===1&&m.result?.protocolVersion==='2026-01-26'){initialized=true;if(event.origin&&event.origin!=='null')origin=event.origin;post({method:'ui/notifications/initialized'});return;}
  if(!initialized)return;
  if(m.method==='ui/notifications/tool-result')accept(m.params);
  if(request&&m.id===request.rid){const q=request;request=null;m.error||m.result?.isError?q.reject(new Error('failed')):q.resolve(m.result?.structuredContent);}
  if(m.method==='ui/resource-teardown'&&Object.hasOwn(m,'id'))post({id:m.id,result:{}});
 });
 approve.addEventListener('click',e=>{if(e.isTrusted)controller?.confirm();});
 cancel.addEventListener('click',e=>{if(e.isTrusted)controller?.cancel();});
 post({id:1,method:'ui/initialize',params:{appInfo:{name:'IELTS learning',version:'0.2.0'},appCapabilities:{},protocolVersion:'2026-01-26'}});
 setTimeout(()=>{if(!accepted)put('progress-status','Chưa nhận được dữ liệu. Hãy mở lại giao diện.');},12000);
}
export function learningResource(uri){
 if(uri!==LEARNING_URI)return null;
 // Self-contained resource: no remote scripts or network access.
 const script='('+browserApp.toString()+')('+[progressView,previewView,outcomeView,createReviewController].map(f=>f.toString()).join(',')+');';
 const html='<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>IELTS — Tiến độ học</title><style>:root{color-scheme:light dark;font:15px system-ui}body{margin:0;padding:14px;background:Canvas;color:CanvasText}main{max-width:720px;margin:auto}h2,h3{margin:8px 0}p,li{line-height:1.5}ul{padding-left:20px}#stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;list-style:none;padding:0}#stats li,section{border:1px solid GrayText;border-radius:8px;padding:9px}section{margin:12px 0}button{font:inherit;padding:9px 14px;margin:5px;border:1px solid GrayText;border-radius:8px;background:Canvas;color:CanvasText}button:disabled{opacity:.55}button:focus-visible{outline:3px solid #8aaafa}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:240px;overflow:auto}small{display:block}</style><main><h2>Tiến độ IELTS</h2><small id="source">Đang kết nối</small><p id="progress-status" role="status">Đang tải tiến độ…</p><ul id="stats"></ul><h3>Hoạt động gần đây theo ngày</h3><ul id="days"></ul><p id="limitations"></p><section id="review" hidden><h3>Xem trước kết quả buổi học</h3><p id="session-status"></p><p id="changes"></p><ul id="events"></ul><details><summary>Chi tiết toàn bộ đề xuất mô phỏng</summary><pre id="manifest"></pre></details><button id="approve" disabled>Xác nhận mô phỏng</button><button id="cancel" disabled>Hủy</button><p id="status" role="status" aria-live="polite"></p><p id="receipt" hidden></p></section></main><script>'+script+'</script></html>';
 return {contents:[{uri,mimeType:MIME,text:html,_meta:{ui:{csp:{connectDomains:[],resourceDomains:[]}}}}]};
}
