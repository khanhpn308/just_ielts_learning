// oidc-provider persistence adapter candidate. Uses the existing pinned
// psycopg runtime; encrypts payloads and hashes lookup keys before storage.
import {createCipheriv,createDecipheriv,createHmac,hkdfSync,randomBytes} from 'node:crypto';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const worker=fileURLToPath(new URL('./oidc-storage.py',import.meta.url));
const LIMIT=350000;
const MAX_TTL=10*365*86400;
function bridge(dsn,doc){
  return new Promise((resolve,reject)=>{
    const child=spawn('python',[worker],{env:{PATH:process.env.PATH,IELTS_OIDC_PG_DSN:dsn,PYTHONDONTWRITEBYTECODE:'1'},stdio:['pipe','pipe','pipe']});
    let output=[],size=0,diagnostic='';
    child.stderr.on('data',c=>{if(diagnostic.length<256)diagnostic+=c.toString('utf8').slice(0,256-diagnostic.length);});
    const fail=()=>reject(new Error('OIDC_STORAGE_UNAVAILABLE'));
    const timer=setTimeout(()=>{child.kill('SIGKILL');fail();},15000);
    child.on('error',()=>{clearTimeout(timer);fail();});
    child.stdin.on('error',fail);
    child.stdout.on('data',c=>{size+=c.length;if(size>LIMIT){child.kill('SIGKILL');fail();}else output.push(c);});
    child.on('close',code=>{clearTimeout(timer);if(code!==0){const m=/^OIDC_STORAGE_OPERATION_DENIED_(INPUT|DSN|CA_FILE|CONNECT|PASSWORD|POOLER_USER|TLS|NETWORK|LIMIT|ROLE_CHECK|QUERY)_(?:[A-Z0-9]{5}|NONE)\s*$/.exec(diagnostic);if(m)console.error(m[0].trim());return fail();}try{resolve(JSON.parse(Buffer.concat(output).toString('utf8')));}catch{fail();}});
    child.stdin.end(JSON.stringify(doc));
  });
}
export function createPersistentAdapter({key,dsn,request}){
  if(typeof key!=='string'||! /^[0-9a-f]{64}$/.test(key))throw new Error('OIDC_STORAGE_KEY_REQUIRED');
  if(!request&&(typeof dsn!=='string'||!dsn))throw new Error('OIDC_STORAGE_DSN_REQUIRED');
  const run=request??(doc=>bridge(dsn,doc));
  const derive=name=>Buffer.from(hkdfSync('sha256',Buffer.from(key,'hex'),Buffer.from('ielts-cloud-oidc-v1'),Buffer.from(name),32));
  const enc=derive('encryption'),idx=derive('indexes');
  function hash(kind,raw){
    if(typeof raw!=='string'||!raw||Buffer.byteLength(raw)>2048)throw new Error('OIDC_ARTIFACT_ID_INVALID');
    return createHmac('sha256',idx).update(JSON.stringify([kind,raw])).digest('hex');
  }
  const aad=(model,id)=>Buffer.from(JSON.stringify([model,id]));
  function seal(model,id,payload){
    const iv=randomBytes(12),cipher=createCipheriv('aes-256-gcm',enc,iv);
    cipher.setAAD(aad(model,id));
    const body=Buffer.concat([cipher.update(JSON.stringify(payload),'utf8'),cipher.final()]);
    return Buffer.concat([iv,cipher.getAuthTag(),body]).toString('base64url');
  }
  function open(model,row){
    const b=Buffer.from(row.sealed,'base64url');
    if(b.length<29)throw new Error('OIDC_ARTIFACT_INVALID');
    const decipher=createDecipheriv('aes-256-gcm',enc,b.subarray(0,12));
    decipher.setAAD(aad(model,row.id));decipher.setAuthTag(b.subarray(12,28));
    const result=JSON.parse(Buffer.concat([decipher.update(b.subarray(28)),decipher.final()]).toString('utf8'));
    if(row.consumed!==null&&row.consumed!==undefined)result.consumed=row.consumed;
    return result;
  }
  return class PersistentAdapter{
    constructor(name){if(typeof name!=='string'||!/^[A-Za-z][A-Za-z0-9]{0,63}$/.test(name))throw new Error('OIDC_MODEL_INVALID');this.name=name;}
    async upsert(id,payload,expiresIn){
      if(!payload||typeof payload!=='object'||Array.isArray(payload))throw new Error('OIDC_PAYLOAD_INVALID');
      if(!Number.isInteger(expiresIn)||expiresIn<1||expiresIn>MAX_TTL)throw new Error('OIDC_TTL_INVALID');
      const digest=hash('id:'+this.name,id),grant=payload.grantId??(this.name==='Grant'?id:null);
      const doc={op:'upsert',model:this.name,id:digest,ttl:expiresIn,sealed:seal(this.name,digest,payload),
        uid:payload.uid?hash('uid:'+this.name,payload.uid):null,
        code:payload.userCode?hash('code:'+this.name,payload.userCode):null,
        grant:grant?hash('grant',grant):null};
      if(doc.sealed.length>262144)throw new Error('OIDC_PAYLOAD_TOO_LARGE');
      await run(doc);
    }
    async lookup(op,kind,value){
      const id=hash(kind+':'+this.name,value);
      const row=await run({op,model:this.name,id});
      if(!row)return undefined;
      if(op==='find'&&row.id!==id)throw new Error('OIDC_ARTIFACT_MISMATCH');
      const data=open(this.name,row);
      if((op==='find_uid'&&data.uid!==value)||(op==='find_code'&&data.userCode!==value))throw new Error('OIDC_INDEX_MISMATCH');
      return data;
    }
    async find(id){return this.lookup('find','id',id);}
    async findByUid(uid){return this.lookup('find_uid','uid',uid);}
    async findByUserCode(code){return this.lookup('find_code','code',code);}
    // Private scope-limited recovery; raw locator and plaintext never leave the adapter.
    async recoverAssessment(grantId,newId,transform){
      if(this.name!=='StudyTicket')throw Error('OIDC_MODEL_INVALID');
      const grant=hash('grant',grantId);
      const row=await run({op:'find_study_review',model:this.name,id:grant});
      if(!row)return null;
      const old=open(this.name,row);
      if(old.grantId!==grantId||old.consumed)return null;
      const next=transform(old);
      if(!next||next.expired)return next;
      const id=hash('id:'+this.name,newId),sealed=seal(this.name,id,next.ticket);
      await run({op:'rotate_study_review',model:this.name,id:row.id,grant,new_id:id,old_sealed:row.sealed,sealed});
      return {output:next.output};
    }
    async consume(id){await run({op:'consume',model:this.name,id:hash('id:'+this.name,id)});}
    async destroy(id){await run({op:'destroy',model:this.name,id:hash('id:'+this.name,id)});}
    async revokeByGrantId(id){await run({op:'revoke',model:this.name,id:hash('grant',id)});}
  };
}
