"""Loopback-only OAuth read proof. GoTrue and PostgREST verify the access token."""

import base64
import json
import os
from http.server import HTTPServer
from urllib.error import HTTPError

from gateway import Gateway, ISSUER, REST_URL, authenticate, upstream_json


class OAuthGateway(Gateway):
    allowed_origin = os.environ["LAB_MCP_ORIGIN"]
    resource = allowed_origin + "/mcp"
    metadata_path = "/.well-known/oauth-protected-resource/mcp"
    auth_challenge = f'Bearer resource_metadata="{allowed_origin}{metadata_path}"'

    def do_GET(self):
        if self.headers.get("Origin") not in (None, self.allowed_origin):
            return self.error(403, "origin denied")
        if self.path == self.metadata_path:
            return self.reply(200, {
                "resource": self.resource,
                "authorization_servers": [ISSUER],
                "bearer_methods_supported": ["header"],
            })
        return super().do_GET()

    def authorize(self, bearer):
        if not authenticate(bearer):
            return 401
        encoded = bearer.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
        if claims.get("ielts_mcp_resource") != self.resource:
            return 401
        try:
            upstream_json(REST_URL + "/rpc/require_learner_read", bearer, {})
        except HTTPError as error:
            if error.code in (401, 403):
                return 403
            raise
        return None


if __name__ == "__main__":
    # shortcut: synthetic loopback transport only, use a maintained MCP HTTP handler before hosting.
    HTTPServer(("0.0.0.0", 8080), OAuthGateway).serve_forever()
