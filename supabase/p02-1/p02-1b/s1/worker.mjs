import { AuthorizationError, OAuthError, OAuthProvider, insufficientScope } from './node_modules/@cloudflare/workers-oauth-provider/dist/oauth-provider.js';

const READ = 'learner-state:read';
const ACCESS_SECONDS = 60;

// shortcut: test-only consent and a single in-memory session, require reviewed browser consent
// and durable grant/session coordination before exposing an authorization endpoint.
let approvedClient;
let provider;

function createProvider(origin) {
  const resource = `${origin}/mcp`;
  return new OAuthProvider({
    apiRoute: '/mcp',
    authorizeEndpoint: '/authorize',
    tokenEndpoint: '/oauth/token',
    resourceMetadata: { resource, authorization_servers: [origin], bearer_methods_supported: ['header'] },
    scopesSupported: [READ],
    requiredScopes: [READ],
    clientIdMetadataDocumentEnabled: false,
    onError: () => {},
    accessTokenTTL: ACCESS_SECONDS,
    refreshTokenTTL: 0,
    tokenExchangeCallback({ props, env }) {
      if (props.session !== env.DELEGATE.session || env.DELEGATE.expires <= Date.now() / 1000 + ACCESS_SECONDS) {
        throw new OAuthError('invalid_grant');
      }
    },
    defaultHandler: {
      async fetch(request, env) {
        if (request.headers.get('X-Fixture-Consent') !== env.CONSENT) return new Response(null, { status: 404 });
        const url = new URL(request.url);
        if (url.pathname === '/fixture/client' && request.method === 'POST') {
          const client = await env.OAUTH_PROVIDER.createClient({
            redirectUris: ['https://client.example.invalid/callback'],
            tokenEndpointAuthMethod: 'none',
          });
          approvedClient ??= client.clientId;
          return Response.json({ client: client.clientId });
        }
        if (url.pathname !== '/authorize' || request.method !== 'GET') return new Response(null, { status: 404 });
        try {
          const auth = await env.OAUTH_PROVIDER.parseAuthRequest(request);
          if (auth.clientId !== approvedClient) return Response.json({ error: 'unauthorized_client' }, { status: 403 });
          if (url.searchParams.getAll('resource').length !== 1 || url.searchParams.get('resource') !== resource) {
            return Response.json({ error: 'invalid_target' }, { status: 400 });
          }
          const { redirectTo } = await env.OAUTH_PROVIDER.completeAuthorization({
            request: auth,
            userId: env.DELEGATE.subject,
            scope: auth.scope.filter((scope) => scope === READ),
            props: { session: env.DELEGATE.session },
            revokeExistingGrants: false,
          });
          return Response.redirect(redirectTo);
        } catch (error) {
          if (error instanceof AuthorizationError) return Response.json({ error: error.code }, { status: 400 });
          throw error;
        }
      },
    },
    apiHandler: {
      async fetch(request, env, ctx) {
        if (new URL(request.url).pathname !== '/mcp' || request.method !== 'POST') {
          return new Response(null, { status: 405 });
        }
        const { subject, session, expires, access } = env.DELEGATE;
        if (ctx.auth.userId !== subject || ctx.auth.clientId !== approvedClient || ctx.props.session !== session) {
          return new Response(null, { status: 403 });
        }
        if (!ctx.auth.scope.includes(READ)) return insufficientScope(ctx.auth, [READ]);
        if (Date.now() / 1000 >= expires) return new Response(null, { status: 401 });
        if (![null, origin].includes(request.headers.get('Origin'))) return new Response(null, { status: 403 });
        const contentType = request.headers.get('Content-Type');
        if (!contentType) return new Response(null, { status: 415 });
        return env.P02.fetch('https://p02.example.invalid/mcp', {
          method: 'POST',
          headers: { 'Content-Type': contentType, Authorization: `Bearer ${access}` },
          body: request.body,
        });
      },
    },
  });
}

export default {
  fetch(request, env, ctx) {
    provider ??= createProvider(env.MCP_ORIGIN);
    return provider.fetch(request, env, ctx);
  },
};
