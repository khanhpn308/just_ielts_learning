// Private DSE preflight bridge; no HTTP or MCP route is registered here.
// Only issuer-owned verification and encrypted nativeStore may supply identity.
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const worker=fileURLToPath(new URL('./native-preflight.py',import.meta.url));
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const tokenPattern=/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;
const envNames=['IELTS_HOSTED_KEY','IELTS_DSE_CA_FILE','IELTS_DSE_INGRESS_PASSWORD','IELTS_DSE_SAVE_PASSWORD'];
function denied(){return new Error('CLOUD_DSE_PREFLIGHT_DENIED');}
export function runWorker(native, operation, payload){
 return new Promise((resolve,reject)=>{
  if(process.env.IELTS_ENABLE_DSE_PREFLIGHT!=='1'||envNames.some(k=>!process.env[k]))return reject(denied());
  const env={PATH:process.env.PATH,PYTHONPATH:process.env.PYTHONPATH,PYTHONDONTWRITEBYTECODE:'1',IELTS_ENABLE_DSE_PREFLIGHT:'1'};
  for(const name of envNames)env[name]=process.env[name];
  if(operation){
   if(process.env.IELTS_ENABLE_DSE_SAVE!=='1')return reject(denied());
   env.IELTS_ENABLE_DSE_SAVE='1';
  }
  const args=operation?[worker,operation]:[worker];
  const child=spawn('python',args,{env,stdio:['pipe','pipe','ignore']});
  let chunks=[],size=0;
  const timer=setTimeout(()=>{child.kill('SIGKILL');reject(denied());},90000);
  child.on('error',()=>{clearTimeout(timer);reject(denied());});
  child.stdin.on('error',()=>{child.kill('SIGKILL');reject(denied());});
  child.stdout.on('data',c=>{size+=c.length;if(size>(operation?131072:1024)){child.kill('SIGKILL');reject(denied());}else chunks.push(c);});
  child.on('close',code=>{clearTimeout(timer);if(code!==0){console.warn('DSE_WORKER_DENIED_'+(['display','prepare','status','confirmed_finish'].includes(operation)?operation.toUpperCase():'PREFLIGHT'));return reject(denied());}try{resolve(JSON.parse(Buffer.concat(chunks).toString('utf8')));}catch{reject(denied());}});
  child.stdin.end(JSON.stringify(operation?{native,payload}:native));
 });
}
export function createNativePreflight({verify,getNative,owner,client,resource,run=runWorker,clock=Date.now}){
 if([verify,getNative,run,clock].some(f=>typeof f!=='function')||[owner,client,resource].some(v=>typeof v!=='string'||!v))throw denied();
 const same=(a,b)=>a&&b&&['owner','client','resource','grantId'].every(k=>a[k]===b[k]);
 return async bearer=>{
  const grant=await verify(bearer);
  if(!grant||grant.owner!==owner||grant.client!==client||grant.resource!==resource||typeof grant.grantId!=='string'||!grant.grantId)throw denied();
  const native=await getNative(grant.grantId);
  if(!native||native.grantId!==grant.grantId||typeof native.token!=='string'||native.token.length>8192||!tokenPattern.test(native.token)||!uuid.test(native.session||'')||!Number.isSafeInteger(native.exp)||native.exp*1000<=clock())throw denied();
  const input={token:native.token,session:native.session,exp:native.exp};
  if(!same(grant,await verify(bearer)))throw denied();
  const result=await run(input);
  if(!same(grant,await verify(bearer)))throw denied();
  const current=await getNative(grant.grantId);
  if(!current||current.grantId!==grant.grantId||current.token!==input.token||current.session!==input.session||current.exp!==input.exp||input.exp*1000<=clock())throw denied();
  if(!result||Object.keys(result).sort().join(',')!=='revision,status,write_authorized'||result.status!=='OK'||!Number.isSafeInteger(result.revision)||result.revision<0||result.write_authorized!==false)throw denied();
  return Object.freeze({status:'OK',revision:result.revision,write_authorized:false});
 };
}
