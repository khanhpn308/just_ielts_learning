"""R04.3 candidate: private native transport, no provisioning or public endpoint.

The trusted operator bootstrap supplies the actual DB driver and credentials.
Fixed pilot direct or session pooler endpoint. No automatic fallback, admin login or settings.
This module is not an MCP tool and must never be exposed to a model.
"""
import json
import os
from pathlib import Path
from uuid import UUID

from native_auth import Denied, OWNER

PROJECT_REF = "lltwknjrtxqmsosmjuwv"
HOST = f"db.{PROJECT_REF}.supabase.co"
POOLER_HOST = "aws-1-ap-southeast-1.pooler.supabase.com"
DIRECT = "direct"
SESSION_POOLER = "session_pooler"
INGRESS = "ielts_r04_ingress"
SAVE = "ielts_r04_save"
OPERATOR = "ielts_r04_operator"
GROUPS = {INGRESS: "ielts_p063_ingress", SAVE: "ielts_p064_save"}
AUTHORITY = {
    "context_v1": "select ielts_p063_private.context_v1(%s::uuid,%s::uuid,%s::uuid,%s::uuid,%s::bigint)",
    "evidence_v1": "select ielts_p063_private.evidence_v1(%s::uuid,%s::uuid,%s::uuid,%s::uuid,%s::bigint,%s::uuid)",
    "attest_v1": "select ielts_p063_private.attest_v1(%s::uuid,%s::uuid,%s::uuid,%s::uuid,%s::bigint,%s::jsonb)",
}
CONSENT_OPS = frozenset({"candidates", "snapshot", "issue", "stop", "revoke"})
DURABLE_OPS = frozenset({"snapshot", "authorize", "activity", "observe", "receipt", "list", "stop",
                         "register", "reconcile", "execute", "read", "present_activity", "reject_activity",
                         "leave_activity", "uncertain", "reconcile_activity"})
ROLE_CHECK = """select session_user::text, current_user::text,
       r.rolcanlogin and not (r.rolsuper or r.rolbypassrls or r.rolcreaterole
                            or r.rolcreatedb or r.rolreplication),
       pg_has_role(session_user, %s, 'USAGE'),
       pg_has_role(session_user, %s, 'MEMBER'),
       not pg_has_role(session_user, 'postgres', 'MEMBER'),
       not pg_has_role(session_user, 'ielts_p063_authority', 'MEMBER'),
       not pg_has_role(session_user, 'ielts_p064_authority', 'MEMBER'),
       not pg_has_role(session_user, 'ielts_p065_executor', 'MEMBER'),
       not pg_has_role(session_user, 'ielts_p064_settings', 'MEMBER')
  from pg_catalog.pg_roles r where r.rolname = session_user"""
BACKEND_TLS_CHECK = """select coalesce((select ssl and version in ('TLSv1.2', 'TLSv1.3')
  from pg_catalog.pg_stat_ssl where pid = pg_catalog.pg_backend_pid()), false),
  current_database() = 'postgres'"""
OPERATOR_CHECK = """select session_user::text, current_user::text,
  r.rolcanlogin and not (r.rolsuper or r.rolbypassrls or r.rolcreaterole
                        or r.rolcreatedb or r.rolreplication or r.rolinherit),
  not exists (select from pg_catalog.pg_auth_members where member = r.oid),
  has_column_privilege(r.oid, 'ielts_r04_approval.approvals', 'request_body', 'INSERT'),
  not has_any_column_privilege(r.oid, 'ielts_r04_approval.approvals', 'SELECT,UPDATE'),
  not has_table_privilege(r.oid, 'ielts_r04_approval.approvals', 'DELETE,TRUNCATE'),
  not has_schema_privilege(r.oid, 'ielts_r04_approval', 'CREATE')
  from pg_catalog.pg_roles r where r.rolname = session_user"""
SESSION_SETTINGS = (
    "set local search_path = pg_catalog",
    "set local statement_timeout = '12s'",
    "set local lock_timeout = '5s'",
)
MAX_JSON = 2_097_152


def canonical_uuid(value):
    if not isinstance(value, str) or str(UUID(value)) != value:
        raise Denied("NATIVE_SCOPE_DENIED")
    return value


def document(value):
    if not isinstance(value, dict):
        raise Denied("NATIVE_DOCUMENT_DENIED")
    raw = json.dumps(value, ensure_ascii=False, allow_nan=False)
    if len(raw.encode("utf-8")) > MAX_JSON:
        raise Denied("NATIVE_DOCUMENT_DENIED")
    return raw


class RestrictedConnection:
    """Fixed connection configuration. Driver must implement psycopg 3 semantics."""

    def __init__(self, role, password, rootcert, *, connect, mode=DIRECT):
        if type(mode) is not str or mode not in (DIRECT, SESSION_POOLER):
            raise Denied("NATIVE_CONNECTION_MODE_DENIED")
        if role not in (*GROUPS, OPERATOR) or not isinstance(password, str) or not password:
            raise Denied("NATIVE_ROLE_DENIED")
        if not isinstance(rootcert, (str, Path)) or not Path(rootcert).is_file():
            raise Denied("NATIVE_CA_REQUIRED")
        self._role = role
        self._mode = mode
        self._password = password
        self._rootcert = str(Path(rootcert).resolve())
        self._connect = connect

    def _run(self, statement, params):
        # libpq also reads environment variables; reject ambient configuration.
        if any(key.startswith("PG") for key in os.environ):
            raise Denied("NATIVE_LIBPQ_ENVIRONMENT_DENIED")
        try:
            # Explicit keyword parameters, never a caller-supplied DSN.
            pooled = self._mode == SESSION_POOLER
            with self._connect(host=POOLER_HOST if pooled else HOST, hostaddr="", port=5432,
                               dbname="postgres",
                               user=f"{self._role}.{PROJECT_REF}" if pooled else self._role,
                               password=self._password, sslmode="verify-full",
                               sslrootcert=self._rootcert, ssl_min_protocol_version="TLSv1.2",
                               connect_timeout=10, gssencmode="disable", autocommit=False) as conn:
                if conn.pgconn.ssl_in_use is not True:
                    raise Denied("NATIVE_CLIENT_TLS_REQUIRED")
                with conn.cursor() as cur:
                    # Apply transaction-local settings explicitly: the pooler need not
                    # forward arbitrary startup options to a reused backend.
                    for setting in SESSION_SETTINGS:
                        cur.execute(setting, ())
                    cur.execute(BACKEND_TLS_CHECK, ())
                    if cur.fetchone() != (True, True):
                        raise Denied("NATIVE_BACKEND_TLS_OR_DATABASE_MISMATCH")
                    # The suffixed pooler wire username must resolve to the original
                    # unqualified PostgreSQL session_user/current_user, never postgres.
                    if self._role == OPERATOR:
                        cur.execute(OPERATOR_CHECK, ())
                        expected = (OPERATOR, OPERATOR, True, True, True, True, True, True)
                    else:
                        opposite = GROUPS[SAVE if self._role == INGRESS else INGRESS]
                        cur.execute(ROLE_CHECK, (GROUPS[self._role], opposite))
                        expected = (self._role, self._role, True, True, False, True, True, True, True, True)
                    if cur.fetchone() != expected:
                        raise Denied("NATIVE_DB_ROLE_MISMATCH")
                    try:
                        cur.execute(statement, params)
                    except Exception as exc:
                        # Classify SQLSTATE only for the fixed non-mutating
                        # P064 snapshot. Writer outcomes stay unknown.
                        if (self._role == SAVE and statement ==
                                "select ielts_p064_private.request_v1(%s::jsonb,%s::text,%s::jsonb)"
                                and len(params) == 3 and params[1] == "snapshot"
                                and getattr(exc, "sqlstate", None) == "42501"):
                            raise Denied("NATIVE_SNAPSHOT_PERMISSION_DENIED") from None
                        raise
                    row = cur.fetchone()
                    if row is None or len(row) != 1:
                        raise Denied("NATIVE_DB_RESULT_INVALID")
                    return row[0]
        except Denied:
            raise
        except Exception:
            # Commit outcome may be unknown. Existing durable receipt logic must
            # reconcile, never interpret transport failure as a successful save.
            raise OSError("NATIVE_DB_UNAVAILABLE_OR_OUTCOME_UNKNOWN") from None


class NativeTransport:
    """Bind exact native identity, installation and client; never trust model scope."""

    def __init__(self, *, session, bearer, installation, resource, client, ingress, save, learning_session=None):
        if (type(ingress) is not RestrictedConnection or ingress._role != INGRESS
                or type(save) is not RestrictedConnection or save._role != SAVE
                or ingress._password == save._password or ingress._mode != save._mode):
            raise Denied("NATIVE_ROLE_SEPARATION_REQUIRED")
        self._session = session
        self._bearer = bearer
        self._installation = canonical_uuid(installation)
        self._learning_session = canonical_uuid(learning_session) if learning_session is not None else None
        if not isinstance(resource, str) or not resource or not isinstance(client, str) or not client:
            raise Denied("NATIVE_SCOPE_DENIED")
        self._resource, self._client = resource, client
        self._ingress, self._save = ingress, save
        self._binding = self._session.verify(bearer)
        if self._binding[0] != OWNER:
            raise Denied("NATIVE_SCOPE_DENIED")

    def verify(self, bearer):
        binding = self._session.verify(bearer)
        if binding != self._binding:
            raise Denied("NATIVE_SCOPE_DENIED")
        return binding

    def _scope(self):
        owner, auth_session, expiry = self.verify(self._bearer)
        return dict(installation_id=self._installation, resource=self._resource, client=self._client,
                    owner_id=owner, auth_session_id=auth_session, jwt_expiry=expiry)

    def authority(self, function, params):
        scope = self._scope()
        if function not in AUTHORITY or not isinstance(params, tuple):
            raise Denied("NATIVE_OPERATION_DENIED")
        length = 5 if function == "context_v1" else 6
        if len(params) != length or params[:2] != (self._installation, scope["owner_id"]) or params[3:5] != (
                scope["auth_session_id"], scope["jwt_expiry"]):
            raise Denied("NATIVE_SCOPE_DENIED")
        canonical_uuid(params[2])
        if self._learning_session is not None and params[2] != self._learning_session:
            raise Denied("NATIVE_SCOPE_DENIED")
        if function == "evidence_v1":
            canonical_uuid(params[5])
        if function == "attest_v1":
            params = params[:5] + (document(params[5]),)
        return self._ingress._run(AUTHORITY[function], params)

    def _request(self, scope, operation, body, *, allowed, statement):
        if operation not in allowed or scope != self._scope():
            raise Denied("NATIVE_SCOPE_OR_OPERATION_DENIED")
        if (not isinstance(body, dict) or (self._learning_session is not None
                and "session_id" in body and body["session_id"] != self._learning_session)):
            raise Denied("NATIVE_SCOPE_DENIED")
        result = self._save._run(statement, (document(scope), operation, document(body)))
        if not isinstance(result, dict):
            raise Denied("NATIVE_DB_RESULT_INVALID")
        return result

    def consent(self, scope, operation, body):
        return self._request(scope, operation, body, allowed=CONSENT_OPS,
                             statement="select ielts_p064_private.request_v1(%s::jsonb,%s::text,%s::jsonb)")

    def durable(self, scope, operation, body):
        return self._request(scope, operation, body, allowed=DURABLE_OPS,
                             statement="select ielts_p065_private.request_v1(%s::jsonb,%s::text,%s::jsonb)")
