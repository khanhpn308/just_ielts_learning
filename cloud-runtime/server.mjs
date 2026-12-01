// Public cloud transport bootstrap. No learner tools or credentials are exposed.
// A healthy HTTP listener is NOT evidence of MCP readiness.
import http from 'node:http';
import {pathToFileURL} from 'node:url';

const health = Object.freeze({status:'ok', component:'ielts-cloud-runtime', mcp_ready:false, learner_read:false, learner_write:false});
function send(res,status,doc,extra={}) {
  res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff',...extra});
  res.end(JSON.stringify(doc));
}
export function createServer() {
  const server = http.createServer({maxHeaderSize:8192,requestTimeout:10000,headersTimeout:5000},(req,res)=>{
    // Never read credentials or request bodies at this deployment stage.
    const path = req.url;
    if (path === '/healthz' || path === '/') {
      if (req.method !== 'GET') return send(res,405,{error:'method_not_allowed'},{Allow:'GET',Connection:'close'});
      return send(res,200,health);
    }
    if (path === '/mcp' || path === '/pilot-resource') {
      return send(res,503,{error:'mcp_not_ready',reason:'authorized_runtime_not_qualified'},{Connection:'close'});
    }
    return send(res,404,{error:'not_found'},{Connection:'close'});
  });
  server.keepAliveTimeout=3000;
  return server;
}
if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  if(process.env.IELTS_ENABLE_CLOUD_READ==='1'){
    try{await import('./issuer.mjs');}catch(err){const known=new Set(['CLOUD_ORIGIN_REQUIRED','EXACT_CALLBACK_REQUIRED','OIDC_STORAGE_KEY_REQUIRED','OIDC_STORAGE_DSN_REQUIRED','OIDC_STORAGE_UNAVAILABLE','CLOUD_PUBLISHABLE_KEY_REQUIRED','OIDC_TTL_INVALID','OIDC_ARTIFACT_INVALID']);console.error('CLOUD_OAUTH_STARTUP_DENIED',known.has(err?.message)?err.message:'UNCLASSIFIED');process.exitCode=1;}
  }else{
  const port=Number(process.env.PORT ?? '10000');
  if (!Number.isInteger(port)||port<1||port>65535) throw new Error('INVALID_PORT');
  const server=createServer();
  server.listen(port,'0.0.0.0',()=>console.log('CLOUD_HTTP_LISTENER_READY; MCP_DISABLED'));
  for (const signal of ['SIGTERM','SIGINT']) process.once(signal,()=>server.close(()=>process.exit(0)));
  }
}
