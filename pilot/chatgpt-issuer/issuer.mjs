// LOCAL SYNTHETIC ONLY. No database, tunnel, public listener or real identity.
import http from 'node:http';
import { createHash, createHmac, generateKeyPairSync, randomBytes, timingSafeEqual } from 'node:crypto';
import Provider, { errors } from 'oidc-provider';

const HOST = '127.0.0.1';
const PORT = 8766;
const ISSUER = 'http://127.0.0.1:8766';
const RESOURCE = ISSUER + '/pilot-resource';
const CLIENT = 'ielts-local-pilot';
const CALLBACK = 'http://127.0.0.1:8765/callback';
const SUBJECT = 'synthetic-learner';
const password = process.env.IELTS_PILOT_PASSWORD;
delete process.env.IELTS_PILOT_PASSWORD;
if (!password || password.length < 16 || password.length > 128) {
  throw new Error('Set an independent synthetic pilot password (16-128 characters).');
}
if (process.env.NODE_ENV === 'production') throw new Error('Local pilot only.');
const hash = value => createHash('sha256').update(value).digest();
const expectedPassword = hash(password);
const csrfKey = randomBytes(32);
const csrf = (uid, prompt) => createHmac('sha256', csrfKey).update(uid + ':' + prompt).digest('hex');
const exact = (a, b) => typeof a === 'string' && typeof b === 'string' && timingSafeEqual(hash(a), hash(b));
const resourceMatches = value => value === RESOURCE || (Array.isArray(value) && value.length === 1 && value[0] === RESOURCE);
const { privateKey } = generateKeyPairSync('rsa', { modulusLength: 2048 });
const signingKey = { ...privateKey.export({ format: 'jwk' }), alg: 'RS256', use: 'sig', kid: randomBytes(16).toString('hex') };

const provider = new Provider(ISSUER, {
  clients: [{
    client_id: CLIENT, client_name: 'IELTS local synthetic pilot',
    application_type: 'native', redirect_uris: [CALLBACK],
    response_types: ['code'], grant_types: ['authorization_code', 'refresh_token'],
    token_endpoint_auth_method: 'none',
  }],
  jwks: { keys: [signingKey] },
  cookies: { keys: [randomBytes(32).toString('hex')],
    short: { secure: false, httpOnly: true, sameSite: 'lax', signed: true },
    long: { secure: false, httpOnly: true, sameSite: 'lax', signed: true } },
  responseTypes: ['code'],
  allowOmittingSingleRegisteredRedirectUri: false,
  pkce: { required: () => true },
  scopes: ['openid', 'offline_access'],
  ttl: { AccessToken: 300, AuthorizationCode: 60, Interaction: 300, RefreshToken: 900, Session: 900, Grant: 900 },
  features: {
    devInteractions: { enabled: false },
    registration: { enabled: false },
    userinfo: { enabled: false },
    revocation: { enabled: true },
    resourceIndicators: {
      enabled: true,
      async defaultResource() { throw new errors.InvalidTarget('explicit resource required'); },
      async getResourceServerInfo(_ctx, indicator, client) {
        if (indicator !== RESOURCE || client.clientId !== CLIENT) throw new errors.InvalidTarget();
        return { scope: 'learner:read', audience: RESOURCE, accessTokenTTL: 300, accessTokenFormat: 'opaque' };
      },
      async useGrantedResource() { return false; },
    },
  },
  interactions: { url: (_ctx, interaction) => '/interaction/' + interaction.uid },
  async findAccount(_ctx, sub) {
    if (sub !== SUBJECT) return undefined;
    return { accountId: SUBJECT, async claims() { return { sub: SUBJECT }; } };
  },
});
provider.proxy = false;

// Strict local authorization policy in addition to library validation. No request-object/PAR
// or other routes accepted as alternate ways to submit authorization parameters.
const callback = provider.callback();
let failures = 0;
let blockedUntil = 0;
function headers(res) {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Referrer-Policy', 'no-referrer');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Frame-Options', 'DENY');
  res.setHeader('Content-Security-Policy', "default-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");
}
function json(res, status, value) {
  headers(res);
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(value));
}
function html(res, body) {
  headers(res);
  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
  res.end('<!doctype html><meta charset="utf-8"><title>IELTS local pilot</title><h1>IELTS synthetic pilot</h1>' + body);
}
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
}
async function form(req) {
  if (req.headers.origin !== ISSUER || !/^application\/x-www-form-urlencoded(?:;|$)/i.test(req.headers['content-type'] || '')) throw new Error('bad form');
  const parts = []; let size = 0;
  for await (const part of req) {
    size += part.length;
    if (size > 4096) throw new Error('form too large');
    parts.push(part);
  }
  const fields = new URLSearchParams(Buffer.concat(parts).toString('utf8'));
  for (const name of new Set(fields.keys())) if (fields.getAll(name).length !== 1) throw new Error('duplicate form field');
  return fields;
}
async function interaction(req, res, url, match) {
  const details = await provider.interactionDetails(req, res);
  const { uid, prompt, params } = details;
  if (uid !== match[1] || params.client_id !== CLIENT || !resourceMatches(params.resource)) throw new Error('invalid interaction');
  if (!['login','consent'].includes(prompt.name)) throw new Error('unsupported prompt');
  const token = csrf(uid, prompt.name);
  const action = '/interaction/' + encodeURIComponent(uid);
  if (req.method === 'GET' && !match[2]) {
    const hidden = '<input type="hidden" name="csrf" value="' + token + '">';
    if (prompt.name === 'login') return html(res, '<p>Local synthetic identity only. Never enter a real account password.</p><form method="post" action="' + action + '/login">' + hidden + '<label>Pilot password <input type="password" name="password" required></label><button>Sign in</button></form>');
    if (details.session?.accountId !== SUBJECT) throw new Error('unexpected subject');
    return html(res, '<p>Client: ' + escapeHtml(CLIENT) + '</p><p>Resource: ' + escapeHtml(RESOURCE) + '</p><p>Requested scopes: ' + escapeHtml(params.scope || '') + '</p><p>Read-only synthetic data; no real database access.</p><form method="post" action="' + action + '/consent">' + hidden + '<button name="decision" value="approve">Approve</button> <button name="decision" value="deny">Deny</button></form>');
  }
  if (req.method !== 'POST' || match[2] !== prompt.name) return json(res, 405, {error:'method_not_allowed'});
  const data = await form(req);
  if (!exact(data.get('csrf'), token)) return json(res, 403, {error:'invalid_interaction'});
  if (prompt.name === 'login') {
    if (Date.now() < blockedUntil) return json(res, 429, {error:'try_later'});
    if (typeof data.get('password') !== 'string' || !timingSafeEqual(hash(data.get('password')), expectedPassword)) {
      if (++failures >= 5) { blockedUntil = Date.now() + 60000; failures = 0; }
      return json(res, 403, {error:'invalid_pilot_password'});
    }
    failures = 0;
    return provider.interactionFinished(req, res, {login:{accountId:SUBJECT}}, {mergeWithLastSubmission:false});
  }
  if (details.session?.accountId !== SUBJECT) throw new Error('unexpected subject');
  if (data.get('decision') === 'deny') return provider.interactionFinished(req, res, {error:'access_denied',error_description:'Learner declined'}, {mergeWithLastSubmission:false});
  if (data.get('decision') !== 'approve') return json(res, 400, {error:'explicit_decision_required'});
  const d = prompt.details;
  const grant = details.grantId ? await provider.Grant.find(details.grantId) : new provider.Grant({accountId:SUBJECT,clientId:CLIENT});
  if (!grant) throw new Error('missing grant');
  if (d.missingOIDCScope) grant.addOIDCScope(d.missingOIDCScope.join(' '));
  if (d.missingOIDCClaims) grant.addOIDCClaims(d.missingOIDCClaims);
  for (const [indicator, scopes] of Object.entries(d.missingResourceScopes || {})) {
    if (indicator !== RESOURCE || scopes.some(s => s !== 'learner:read')) throw new Error('unexpected resource scope');
    grant.addResourceScope(indicator, scopes.join(' '));
  }
  const grantId = await grant.save();
  return provider.interactionFinished(req, res, {consent:{grantId}}, {mergeWithLastSubmission:true});
}

const server = http.createServer(async (req, res) => {
  try {
    // No proxy trust or public host headers in this local-only stage.
    if (req.headers.host !== HOST + ':' + PORT || req.headers.forwarded || req.headers['x-forwarded-host'] || req.headers['x-forwarded-proto']) return json(res, 400, {error:'loopback_only'});
    const url = new URL(req.url, ISSUER);
    if (url.origin !== ISSUER) return json(res,400,{error:'loopback_only'});
    const match = /^\/interaction\/([A-Za-z0-9_-]+)(?:\/(login|consent))?$/.exec(url.pathname);
    if (match) return await interaction(req, res, url, match);
    if (url.pathname === '/pilot-resource') {
      if (req.method !== 'GET' || url.search) return json(res,405,{error:'method_not_allowed'});
      const bearer = /^Bearer ([A-Za-z0-9_-]{16,512})$/.exec(req.headers.authorization || '');
      const at = bearer && await provider.AccessToken.find(bearer[1]);
      const grant = at && await provider.Grant.find(at.grantId);
      if (!at || !grant || at.isExpired || grant.isExpired || at.accountId !== SUBJECT || at.clientId !== CLIENT || !resourceMatches(at.aud) || !at.scopes.has('learner:read')) {
        res.setHeader('WWW-Authenticate','Bearer error="invalid_token"');
        return json(res,401,{error:'invalid_token'});
      }
      return json(res,200,{status:'OK',subject:SUBJECT,scope:'learner:read',synthetic:true});
    }
    if (url.pathname === '/auth' && req.method === 'GET') {
      // Exact single resource; deny omissions, duplicate resource, request-object and unsafe PKCE.
      if (url.searchParams.getAll('resource').length !== 1 || url.searchParams.get('resource') !== RESOURCE)
        return json(res,400,{error:'invalid_target'});
      if (url.searchParams.getAll('code_challenge_method').length !== 1 || url.searchParams.get('code_challenge_method') !== 'S256' || !url.searchParams.get('code_challenge') || url.searchParams.has('request') || url.searchParams.has('request_uri'))
        return json(res,400,{error:'invalid_request'});
    } else if (url.pathname === '/auth' && req.method !== 'GET') {
      return json(res,405,{error:'method_not_allowed'});
    }
    return callback(req,res);
  } catch {
    if (!res.headersSent) json(res,400,{error:'pilot_request_rejected'});
    else if (!res.writableEnded) res.end();
  }
});
server.requestTimeout = 15000;
server.headersTimeout = 10000;
server.listen(PORT,HOST,()=>console.log('READY local synthetic issuer at ' + ISSUER));
