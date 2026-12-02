// One bounded, explicit learner context RPC. No default or startup reads.
const scopes=Object.freeze({
 profile:[],progress:['from','to','grain'],review_due:['as_of','overdue_only','include_errors'],
 errors:['skill','session_id','from','to'],history:['skill','from','to','status'],
 vocabulary_history:['kind','period','session_id','from','to','activity'],
 assessment_history:['skill','session_id','from','to'],resume:['session_id','skill']
});
const booleans=new Set(['overdue_only','include_errors']);
export const contextSchema={type:'object',additionalProperties:false,required:['intent'],properties:{
 intent:{type:'string',enum:Object.keys(scopes)},
 scope:{type:'object',additionalProperties:false,properties:Object.fromEntries([...new Set(Object.values(scopes).flat())].map(k=>[k,booleans.has(k)?{type:'boolean'}:{type:'string',maxLength:128}]))}
}};
export function validContextArgs(args){
 if(!args||typeof args!=='object'||Array.isArray(args)||Object.keys(args).some(k=>!['intent','scope'].includes(k))||!Object.hasOwn(scopes,args.intent))return false;
 const s=Object.hasOwn(args,'scope')?args.scope:{};
 return !!s&&typeof s==='object'&&!Array.isArray(s)&&Object.entries(s).every(([k,v])=>scopes[args.intent].includes(k)&&(booleans.has(k)?typeof v==='boolean':typeof v==='string'&&v.length>0&&v.length<=128));
}
export function validContextResult(result,args){
 return result?.version==='learning-context-v1'&&result.operation==='get_learning_context'&&result.source==='supabase_p05'&&result.intent===args.intent&&
 Number.isSafeInteger(result.revision)&&result.revision>=0&&typeof result.timezone==='string'&&result.write_performed===false&&
 ['OK','PARTIAL','UNAVAILABLE'].includes(result.status)&&result.logical_learner_reads===1&&
 Number.isSafeInteger(result.internal_p05_calls)&&result.internal_p05_calls>=1&&result.internal_p05_calls<=3&&
 !!result.sections&&typeof result.sections==='object'&&!Array.isArray(result.sections)&&
 Object.values(result.sections).every(s=>s?.status==='OK'&&s.revision===result.revision&&Array.isArray(s.records))&&
 Array.isArray(result.limitations)&&Array.isArray(result.unavailable_sections)&&Buffer.byteLength(JSON.stringify(result))<=131072;
}
