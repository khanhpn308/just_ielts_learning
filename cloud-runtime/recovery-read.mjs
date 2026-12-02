// Read-only child process receives the exact native binding, never save credentials.
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
export const recoveryOperations=Object.freeze({
 resume_learning:'Restore persisted learner state, unfinished checkpoint and due reviews before continuing.',
 get_due_reviews:'Read the learner’s due reviews as of today.',
 get_learning_history:'Read bounded recent session history and studied vocabulary and collocations.',
 get_error_log:'Read current open error records.',
 get_study_plan:'Read the learner’s available curriculum tracks and topics. Pilot scope only.'
});
const worker=fileURLToPath(new URL('./recovery-read.py',import.meta.url));
export function recoveryRead(native,name){
 return new Promise((resolve,reject)=>{
  const deny=()=>reject(Error('CLOUD_RECOVERY_READ_DENIED'));
  if(!Object.hasOwn(recoveryOperations,name)||!process.env.IELTS_HOSTED_KEY)return deny();
  const env={PATH:process.env.PATH,PYTHONPATH:process.env.PYTHONPATH,PYTHONDONTWRITEBYTECODE:'1',IELTS_HOSTED_KEY:process.env.IELTS_HOSTED_KEY};
  const child=spawn('python',[worker,name],{env,stdio:['pipe','pipe','ignore']});
  const chunks=[];let size=0;
  const timer=setTimeout(()=>{child.kill('SIGKILL');deny();},90000);
  child.on('error',()=>{clearTimeout(timer);deny();});
  child.stdin.on('error',()=>{child.kill('SIGKILL');deny();});
  child.stdout.on('data',c=>{size+=c.length;if(size>131072){child.kill('SIGKILL');deny();}else chunks.push(c);});
  child.on('close',code=>{
   clearTimeout(timer);
   if(code!==0)return deny();
   try{
    const doc=JSON.parse(Buffer.concat(chunks).toString('utf8'));
    if(doc?.source!=='supabase_p05'||doc.pilot!==true||doc.operation!==name||doc.write_performed!==false||!['OK','PARTIAL','UNAVAILABLE'].includes(doc.status))return deny();
    resolve(doc);
   }catch{return deny();}
  });
  child.stdin.end(JSON.stringify({token:native.token,session:native.session,exp:native.exp}));
 });
}
