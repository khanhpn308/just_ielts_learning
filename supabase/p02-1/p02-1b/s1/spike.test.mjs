import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash, randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import { Miniflare } from 'miniflare';

const root = fileURLToPath(new URL('../../../../', import.meta.url));
const auth = 'http://127.0.0.1:55421';
const gateway = 'http://127.0.0.1:55422/mcp';
const origin = 'http://127.0.0.1:25431';
const resource = `${origin}/mcp`;
const callback = 'https://client.example.invalid/callback';
const scope = 'learner-state:read';
const own = '00000000-0000-4000-8000-000000000001';
const other = '00000000-0000-4000-8000-000000000002';
const envFile = `/dev/shm/ielts-p021-${process.getuid()}/lab.env`;
const pilot = 'supabase/p02-1/pilot.sh';
const compose = ['--context', 'default', 'compose', '-p', 'ielts-p02-1', '--env-file', envFile,
  '-f', 'supabase/p02/compose.yaml', '-f', 'supabase/p02-1/compose.yaml'];

function command(program, args, input) {
  try {
    return execFileSync(program, args, { cwd: root, input, encoding: 'utf8', stdio: ['pipe', 'pipe', 'pipe'], timeout: 90000 });
  } catch (error) {
    throw new Error(`${program} lab command failed (${error.status ?? error.code})`);
  }
}

function directRpc(access, name = 'get_my_profile') {
  const probe = `
import json, sys, urllib.request, urllib.error
token, name = json.load(sys.stdin)
request = urllib.request.Request('http://rest:3000/rpc/' + name, b'{}', headers={
    'Content-Type': 'application/json', 'Content-Profile': 'ielts_p02_api', 'Authorization': 'Bearer ' + token})
try:
    response = urllib.request.urlopen(request, timeout=3)
except urllib.error.HTTPError as error:
    response = error
print(response.status)
`;
  return Number(command('docker', [...compose, 'exec', '-T', 'gateway', 'python', '-c', probe], JSON.stringify([access, name])));
}

function post(url, payload, token) {
  return fetch(url, {
    method: 'POST', redirect: 'error', signal: AbortSignal.timeout(5000),
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: JSON.stringify(payload),
  });
}

async function form(send, url, values) {
  return send(url, { method: 'POST', redirect: 'manual', body: new URLSearchParams(values) });
}

function oauthRequest(clientId, redirect, target, permission) {
  const verifier = randomBytes(48).toString('base64url');
  const state = randomBytes(24).toString('base64url');
  return { verifier, params: {
    client_id: clientId, redirect_uri: redirect, resource: target, scope: permission, state, response_type: 'code',
    code_challenge_method: 'S256', code_challenge: createHash('sha256').update(verifier).digest('base64url'),
  } };
}

function tokenRequest(flow, code) {
  const { client_id, redirect_uri, resource } = flow.params;
  return { grant_type: 'authorization_code', client_id, redirect_uri, resource, code, code_verifier: flow.verifier };
}

function claims(access) {
  return JSON.parse(Buffer.from(access.split('.')[1], 'base64url'));
}

async function login(config, slot, canaries) {
  const response = await post(`${auth}/token?grant_type=password`, {
    email: `p02-${slot.toLowerCase()}@example.invalid`, password: config[`P02_LEARNER_${slot}_PASSWORD`],
  });
  assert.equal(response.status, 200);
  const session = await response.json();
  canaries.push(session.access_token, session.refresh_token);
  const user = await fetch(`${auth}/user`, { headers: { Authorization: `Bearer ${session.access_token}` }, redirect: 'error' });
  assert.equal(user.status, 200);
  const verifiedUser = await user.json();
  const jwt = claims(session.access_token);
  assert.ok(jwt.sub === verifiedUser.id && jwt.iss === auth && jwt.aud === 'authenticated'
    && jwt.role === 'authenticated' && jwt.is_anonymous === false && typeof jwt.session_id === 'string');
  return { access: session.access_token, subject: verifiedUser.id, session: jwt.session_id, expires: jwt.exp };
}

async function recheckGoTrue(native, canaries) {
  const loopback = 'http://127.0.0.1:55424/callback';
  const registration = await post(`${auth}/oauth/clients/register`, {
    client_name: 'S1 local conformance', redirect_uris: [loopback], token_endpoint_auth_method: 'none',
    grant_types: ['authorization_code', 'refresh_token'], response_types: ['code'],
  });
  assert.equal(registration.status, 201);
  const flow = oauthRequest((await registration.json()).client_id, loopback, 'https://mcp.example.invalid/mcp', 'email');
  const response = await fetch(`${auth}/oauth/authorize?${new URLSearchParams(flow.params)}`, { redirect: 'manual' });
  assert.ok([302, 303].includes(response.status));
  const id = new URL(response.headers.get('Location')).searchParams.get('authorization_id');
  assert.ok(id);
  const pending = `${auth}/oauth/authorizations/${id}`;
  const details = await fetch(pending, { headers: { Authorization: `Bearer ${native.access}` }, redirect: 'error' });
  assert.equal(details.status, 200);
  assert.equal((await details.json()).scope, 'email');
  const consent = await post(`${pending}/consent`, { action: 'approve' }, native.access);
  assert.equal(consent.status, 200);
  const code = new URL((await consent.json()).redirect_url).searchParams.get('code');
  assert.ok(code);
  const result = await form(fetch, `${auth}/oauth/token`, {
    ...tokenRequest(flow, code), resource: 'https://different.example.invalid/mcp',
  });
  assert.ok([200, 201].includes(result.status));
  const token = await result.json();
  const jwt = claims(token.access_token);
  assert.ok(jwt.aud === 'authenticated' && !Object.hasOwn(jwt, 'resource'));
  assert.equal(directRpc(token.access_token), 403);
  canaries.push(id, code, flow.verifier, token.access_token, token.refresh_token);
}

test('published Worker, GoTrue and restricted PostgREST reads', { timeout: 180000 }, async (t) => {
  command('bash', [pilot, 'start']);
  t.after(() => command('bash', [pilot, 'down']));
  const config = Object.fromEntries(readFileSync(envFile, 'utf8').trim().split('\n').map((line) => line.split('=')));
  command('docker', [...compose, 'exec', '-T', 'db', 'psql', '-h', '127.0.0.1', '-X', '-U', 'supabase_admin', '-d', 'postgres',
    '-v', 'ON_ERROR_STOP=1', '--single-transaction'], readFileSync(new URL('./session-guard.sql', import.meta.url), 'utf8'));
  const consent = randomBytes(32).toString('base64url');
  const canaries = [consent, ...Object.values(config)];
  const [a, b] = await Promise.all([login(config, 'A', canaries), login(config, 'B', canaries)]);
  const mf = new Miniflare({
    host: '127.0.0.1', telemetry: { enabled: false }, compatibilityDate: '2026-07-22',
    modules: ['worker.mjs', 'node_modules/@cloudflare/workers-oauth-provider/dist/oauth-provider.js']
      .map((path) => ({ path, type: 'ESModule' })),
    kvNamespaces: ['OAUTH_KV'], bindings: { MCP_ORIGIN: origin, CONSENT: consent, DELEGATE: a },
    serviceBindings: { P02: async (request) => fetch(gateway, {
      method: 'POST',
      headers: { 'Content-Type': request.headers.get('Content-Type'), Authorization: request.headers.get('Authorization') },
      body: await request.arrayBuffer(), redirect: 'error', signal: AbortSignal.timeout(5000),
    }) },
  });
  t.after(() => mf.dispose());
  const send = mf.dispatchFetch.bind(mf);
  const fixtureHeaders = { 'X-Fixture-Consent': consent };
  const call = (token, method, params = {}, endpoint = resource) => send(endpoint, {
    method: 'POST', headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }),
  });
  const tool = (token, name, args = {}) => call(token, 'tools/call', { name, arguments: args });
  const value = async (response) => {
    assert.equal(response.status, 200);
    const payload = await response.text();
    assert.ok(canaries.every((secret) => !secret || !payload.includes(secret)));
    return JSON.parse(JSON.parse(payload).result.content[0].text);
  };

  await t.test('P02 pilot preserves the local bearer route and direct native session boundary', async () => {
    assert.ok(a.subject !== b.subject && a.session !== b.session);
    assert.equal(directRpc(a.access), 200);
    assert.equal(directRpc(b.access), 200);
    assert.equal(await value(await post(gateway, {
      jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'get_my_profile' },
    }, b.access)).then((profile) => profile.timezone), 'Pacific/Auckland');
    assert.equal(directRpc(a.access, 'execute_sql'), 404);
    for (const token of ['invalid', '']) assert.equal(directRpc(token), 401);
  });

  await t.test('GoTrue stable form exchange still lacks resource binding and its OAuth bearer fails the S1 direct guard',
    () => recheckGoTrue(a, canaries));

  const registration = await send(`${origin}/fixture/client`, { method: 'POST', headers: fixtureHeaders });
  assert.equal(registration.status, 200);
  const client = (await registration.json()).client;
  const secondRegistration = await send(`${origin}/fixture/client`, { method: 'POST', headers: fixtureHeaders });
  assert.equal(secondRegistration.status, 200);
  const unapprovedClient = (await secondRegistration.json()).client;
  const authorize = (params, headers = fixtureHeaders) => send(`${origin}/authorize?${new URLSearchParams(params)}`,
    { headers, redirect: 'manual' });
  const exchange = (params) => form(send, `${origin}/oauth/token`, params);
  async function codeFor(flow) {
    const response = await authorize(flow.params);
    assert.equal(response.status, 302);
    const location = new URL(response.headers.get('Location'));
    const code = location.searchParams.get('code');
    assert.ok(location.origin + location.pathname === callback && location.searchParams.get('state') === flow.params.state
      && location.searchParams.get('iss') === origin && code);
    canaries.push(code, flow.verifier, flow.params.state);
    return code;
  }

  await t.test('RFC 8414 and path-aware RFC 9728 discovery', async () => {
    const challenge = await call(null, 'initialize');
    assert.equal(challenge.status, 401);
    const metadataUrl = `${origin}/.well-known/oauth-protected-resource/mcp`;
    assert.ok(challenge.headers.get('WWW-Authenticate')?.includes(`resource_metadata="${metadataUrl}"`));
    const metadata = await (await send(metadataUrl)).json();
    assert.equal(metadata.resource, resource);
    assert.deepEqual(metadata.authorization_servers, [origin]);
    const server = await (await send(`${origin}/.well-known/oauth-authorization-server`)).json();
    assert.equal(server.issuer, origin);
    assert.deepEqual(server.code_challenge_methods_supported, ['S256']);
    assert.equal(server.authorization_response_iss_parameter_supported, true);
    assert.equal(server.registration_endpoint, undefined);
  });

  const flow = oauthRequest(client, callback, resource, scope);
  await t.test('allowlisted consent, exact resource, redirect URI and S256 are required', async () => {
    assert.equal((await authorize(flow.params, {})).status, 404);
    assert.equal((await authorize({ ...flow.params, client_id: unapprovedClient })).status, 403);
    for (const override of [
      { code_challenge: '' }, { code_challenge_method: 'plain' }, { redirect_uri: `${callback}/wrong` },
      { resource: '' }, { resource: 'relative' }, { resource: `${origin}/other` }, { client_id: 'unregistered' },
    ]) {
      const response = await authorize({ ...flow.params, ...override });
      assert.equal(response.status, 400);
      assert.equal(response.headers.get('Location'), null);
    }
  });

  const values = tokenRequest(flow, await codeFor(flow));
  await t.test('mismatched exchange resource and invalid or missing verifier are denied', async () => {
    for (const override of [{ resource: `${origin}/other` }, { code_verifier: 'x'.repeat(64) }, { code_verifier: '' }]) {
      assert.equal((await exchange({ ...values, ...override })).status, 400);
    }
  });

  async function issued(request) {
    const response = await exchange(request);
    assert.equal(response.status, 200);
    const result = await response.json();
    assert.ok(result.resource === resource && typeof result.access_token === 'string' && !result.refresh_token);
    canaries.push(result.access_token);
    return result.access_token;
  }
  const access = await issued(values);
  const expiryProbe = oauthRequest(client, callback, resource, scope);
  const expiresAt = Date.now() + 61500;
  const expiryToken = await issued(tokenRequest(expiryProbe, await codeFor(expiryProbe)));

  await t.test('MCP routes return only the allowed tools and owner-bound results', async () => {
    const list = await call(access, 'tools/list');
    assert.equal(list.status, 200);
    assert.deepEqual((await list.json()).result.tools.map(({ name }) => name),
      ['health_check', 'get_my_profile', 'get_event_receipt']);
    assert.deepEqual(await value(await tool(access, 'health_check')), { status: 'ok' });
    assert.equal((await value(await tool(access, 'get_my_profile'))).timezone, 'Asia/Ho_Chi_Minh');
    assert.equal((await value(await tool(access, 'get_event_receipt', { event_id: own }))).event_id, own);
    assert.equal(await value(await tool(access, 'get_event_receipt', { event_id: other })), null);
    const denied = await tool(access, 'execute_sql');
    assert.equal(denied.status, 200);
    assert.equal((await denied.json()).error.code, -32602);
  });

  await t.test('proof keeps the MCP and database bearers separate and denies absent scope', async () => {
    assert.equal((await tool(a.access, 'get_my_profile')).status, 401);
    assert.equal((await tool('invalid', 'get_my_profile')).status, 401);
    assert.equal(directRpc(access), 401);
    const noScope = oauthRequest(client, callback, resource, '');
    const noScopeToken = await issued(tokenRequest(noScope, await codeFor(noScope)));
    const denied = await tool(noScopeToken, 'get_my_profile');
    assert.equal(denied.status, 403);
    assert.ok(denied.headers.get('WWW-Authenticate')?.includes('insufficient_scope'));
  });

  await t.test('sequential code reuse revokes prior access in the emulator', async () => {
    assert.equal((await exchange(values)).status, 400);
    assert.equal((await tool(access, 'get_my_profile')).status, 401);
  });

  await t.test('one authorization code has at most one successful exchange under concurrent requests', async () => {
    const concurrent = oauthRequest(client, callback, resource, scope);
    const request = tokenRequest(concurrent, await codeFor(concurrent));
    const replies = await Promise.all([exchange(request), exchange(request)]);
    for (const response of replies) {
      if (response.ok) canaries.push((await response.json()).access_token);
    }
    assert.equal(replies.filter((response) => response.ok).length, 1);
    assert.ok(replies.every((response) => response.status === 200 || response.status === 400));
  });

  await t.test('delegated logout denies the live MCP grant and direct RPC before bearer expiry', async () => {
    assert.equal((await tool(expiryToken, 'get_my_profile')).status, 200);
    const logout = await post(`${auth}/logout?scope=local`, {}, a.access);
    assert.equal(logout.status, 204);
    assert.ok(a.expires > Date.now() / 1000 && Date.now() < expiresAt);
    assert.equal((await tool(expiryToken, 'get_my_profile')).status, 401);
    assert.equal(directRpc(a.access), 403);
    assert.equal(directRpc(b.access), 200);
  });

  await t.test('issued MCP access expires at the resource in the emulator', async () => {
    await delay(Math.max(expiresAt - Date.now(), 0));
    const expired = await tool(expiryToken, 'get_my_profile');
    assert.equal(expired.status, 401);
    assert.ok(expired.headers.get('WWW-Authenticate')?.includes('invalid_token'));
  });

  await t.test('Docker service logs omit the generated credentials and private fixture payload', () => {
    const logs = command('docker', [...compose, 'logs', '--no-color']);
    assert.ok([...canaries, 'P02-PRIVATE-PAYLOAD-CANARY'].every((secret) => !secret || !logs.includes(secret)));
  });
});
