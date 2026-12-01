// R04.7A: disposable UI protocol probe. No DB, learning events or real consent.
import { randomBytes, createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
export const URI = 'ui://ielts/r04-synthetic-review.html';
export const MIME = 'text/html;profile=mcp-app';
const html = readFileSync(new URL('./ui-pilot.html', import.meta.url), 'utf8');
const summary = Object.freeze({synthetic:true, new_words:5, reviewed:3, errors:2, persisted:false});
const digest = createHash('sha256').update(JSON.stringify(summary)).digest('hex');
const empty = {type:'object',properties:{},additionalProperties:false};
const schemes = [{type:'oauth2',scopes:['learner:read']}];
export const tools = [
  {name:'show_synthetic_review',title:'IELTS synthetic save review',description:'Display a fixed fictional lesson summary for UI testing only. No learning data or save.',
   inputSchema:empty,annotations:{readOnlyHint:true,destructiveHint:false,openWorldHint:false},
   securitySchemes:schemes,_meta:{securitySchemes:schemes,ui:{resourceUri:URI,visibility:['model','app']}}},
  {name:'record_synthetic_decision',title:'Record synthetic UI decision',description:'Acknowledge a single disposable UI test decision. Not learning consent and never writes to a database.',
   inputSchema:{type:'object',properties:{nonce:{type:'string',pattern:'^[a-f0-9]{64}$'},digest:{type:'string',pattern:'^[a-f0-9]{64}$'},decision:{enum:['approve','decline']}},required:['nonce','digest','decision'],additionalProperties:false},
   annotations:{readOnlyHint:false,destructiveHint:false,idempotentHint:false,openWorldHint:false},
   securitySchemes:schemes,_meta:{securitySchemes:schemes,ui:{visibility:['app']}}}
];
export const resources = [{uri:URI,name:'Synthetic IELTS review',mimeType:MIME}];
export function resource(uri) {
  return uri === URI ? {contents:[{uri:URI,mimeType:MIME,text:html,_meta:{ui:{csp:{connectDomains:[],resourceDomains:[]}}}}]} : null;
}
function result(status, extra={}) {
  return {content:[{type:'text',text:status+' — synthetic test only; no data saved.'}],
    structuredContent:{status,synthetic:true,persisted:false,...extra}};
}
function reject() { return {...result('REJECTED'),isError:true}; }
function object(x) { return x!==null && typeof x==='object' && !Array.isArray(x); }
export function makeUiPilot({now=Date.now}={}) {
  let pending;
  return Object.freeze({
    call(grant,name,args) {
      if(typeof grant!=='string'||!grant||!object(args)) return reject();
      if(name==='show_synthetic_review'){
        if(Object.keys(args).length) return reject();
        const nonce=randomBytes(32).toString('hex');
        pending={grant,nonce,expires:now()+120000};
        return {...result('REVIEW_READY',summary),_meta:{nonce,digest}};
      }
      if(name!=='record_synthetic_decision'||Object.keys(args).length!==3
         ||!['approve','decline'].includes(args.decision)||!pending||pending.expires<=now()
         ||pending.grant!==grant||pending.nonce!==args.nonce||digest!==args.digest) return reject();
      pending=undefined;
      // Receipt is only a UI protocol observation; not proof of human presence.
      return result(args.decision==='approve'?'TEST_APPROVED':'TEST_DECLINED');
    }
  });
}
