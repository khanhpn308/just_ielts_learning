import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from './server.mjs';
test('cloud HTTP health and closed learner routes',async()=>{
  const s=createServer();
  await new Promise(resolve=>s.listen(0,'127.0.0.1',resolve));
  try{
    const base='http://127.0.0.1:'+s.address().port;
    for(const path of ['/','/healthz']){
      const r=await fetch(base+path);
      assert.equal(r.status,200);
      assert.deepEqual(await r.json(),{status:'ok',component:'ielts-cloud-runtime',mcp_ready:false,learner_read:false,learner_write:false});
      assert.equal(r.headers.get('cache-control'),'no-store');
    }
    for(const path of ['/mcp','/pilot-resource']){
      for(const method of ['GET','POST','DELETE']){
        const r=await fetch(base+path,{method,headers:{Authorization:'Bearer untrusted'},...(method==='POST'?{body:'{"method":"tools/call"}'}:{})});
        assert.equal(r.status,503);
        assert.equal((await r.json()).error,'mcp_not_ready');
      }
    }
    assert.equal((await fetch(base+'/healthz',{method:'POST'})).status,405);
    assert.equal((await fetch(base+'/unknown')).status,404);
  }finally{await new Promise(resolve=>s.close(resolve));}
});
