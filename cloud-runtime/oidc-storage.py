"""Private parameterized OAuth persistence worker. Never a public endpoint."""
import json
import os
import re
import sys

import psycopg
from psycopg.conninfo import conninfo_to_dict

ROLE = "ielts_cloud_oidc"
STAGE = "INPUT"
TABLE = "ielts_cloud_oidc_private.artifact"
REVOKED = "ielts_cloud_oidc_private.revoked"
MAX_TTL = 10 * 365 * 86400
MAX_REQUEST = 350000
HEX = re.compile(r"^[0-9a-f]{64}$")
MODEL = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,63}$")


def digest(value, optional=False):
    if value is None and optional:
        return None
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError("invalid digest")
    return value


def execute(cur, doc):
    op, model = doc["op"], doc["model"]
    if not isinstance(model, str) or not MODEL.fullmatch(model):
        raise ValueError("invalid model")
    if op == "revoke":
        grant = digest(doc["id"])
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (grant,))
        cur.execute(f"""INSERT INTO {REVOKED} (grant_hash,expires_at)
          VALUES (%s, clock_timestamp() + interval '3650 days')
          ON CONFLICT(grant_hash) DO UPDATE SET expires_at=excluded.expires_at""", (grant,))
        cur.execute(f"DELETE FROM {TABLE} WHERE grant_hash=%s", (grant,))
        return None
    ident = digest(doc["id"])
    if op == "find_study_review":
        if model != "StudyTicket":
            raise ValueError("invalid recovery model")
        cur.execute(f"""SELECT id_hash,sealed,consumed_at FROM {TABLE} a
            WHERE model=%s AND grant_hash=%s AND consumed_at IS NULL
              AND expires_at>clock_timestamp()
              AND NOT EXISTS (SELECT 1 FROM {REVOKED} r WHERE r.grant_hash=a.grant_hash AND r.expires_at>clock_timestamp())
            ORDER BY expires_at DESC,id_hash LIMIT 1""", (model,ident))
        row=cur.fetchone()
        return dict(zip(("id","sealed","consumed"),row)) if row else None
    if op == "rotate_study_review":
        if model != "StudyTicket":
            raise ValueError("invalid recovery model")
        grant,new_id=digest(doc["grant"]),digest(doc["new_id"])
        old_sealed,sealed=doc["old_sealed"],doc["sealed"]
        if not all(isinstance(v,str) and 1<=len(v)<=262144 for v in (old_sealed,sealed)):
            raise ValueError("invalid ciphertext")
        cur.execute(f"""UPDATE {TABLE} a SET id_hash=%s,sealed=%s
            WHERE model=%s AND id_hash=%s AND grant_hash=%s AND sealed=%s
              AND consumed_at IS NULL AND expires_at>clock_timestamp()
              AND NOT EXISTS (SELECT 1 FROM {REVOKED} r WHERE r.grant_hash=a.grant_hash AND r.expires_at>clock_timestamp())
            RETURNING id_hash""",(new_id,sealed,model,ident,grant,old_sealed))
        if not cur.fetchone():
            raise ValueError("review already changed")
        return None
    if op == "upsert":
        ttl, sealed = doc["ttl"], doc["sealed"]
        if type(ttl) is not int or not 1 <= ttl <= MAX_TTL:
            raise ValueError("invalid ttl")
        if not isinstance(sealed, str) or not 1 <= len(sealed) <= 262144:
            raise ValueError("invalid ciphertext")
        uid, code, grant = (digest(doc.get(k), True) for k in ("uid", "code", "grant"))
        if grant:
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (grant,))
            cur.execute(f"SELECT 1 FROM {REVOKED} WHERE grant_hash=%s AND expires_at>clock_timestamp()", (grant,))
            if cur.fetchone():
                raise ValueError("revoked grant")
        cur.execute(f"""INSERT INTO {TABLE} (model,id_hash,uid_hash,code_hash,grant_hash,sealed,expires_at)
           VALUES (%s,%s,%s,%s,%s,%s,clock_timestamp()+%s*interval '1 second')
           ON CONFLICT(model,id_hash) DO UPDATE SET
             uid_hash=excluded.uid_hash,code_hash=excluded.code_hash,grant_hash=excluded.grant_hash,
             sealed=excluded.sealed,expires_at=excluded.expires_at
           WHERE {TABLE}.consumed_at IS NULL
             AND {TABLE}.grant_hash IS NOT DISTINCT FROM excluded.grant_hash
           RETURNING id_hash""", (model,ident,uid,code,grant,sealed,ttl))
        if not cur.fetchone():
            raise ValueError("consumed artifact or changed grant")
        return None
    if op in ("find", "find_uid", "find_code"):
        column = {"find":"id_hash", "find_uid":"uid_hash", "find_code":"code_hash"}[op]
        cur.execute(f"""SELECT id_hash,sealed,consumed_at FROM {TABLE} a
            WHERE model=%s AND {column}=%s AND expires_at>clock_timestamp()
              AND NOT EXISTS (SELECT 1 FROM {REVOKED} r WHERE r.grant_hash=a.grant_hash AND r.expires_at>clock_timestamp())
            LIMIT 2""", (model,ident))
        rows = cur.fetchall()
        if len(rows) > 1:
            raise ValueError("ambiguous index")
        return dict(zip(("id","sealed","consumed"), rows[0])) if rows else None
    if op == "consume":
        cur.execute(f"""UPDATE {TABLE} a SET consumed_at=floor(extract(epoch from clock_timestamp()))::bigint
            WHERE model=%s AND id_hash=%s AND expires_at>clock_timestamp() AND consumed_at IS NULL
            AND NOT EXISTS (SELECT 1 FROM {REVOKED} r WHERE r.grant_hash=a.grant_hash AND r.expires_at>clock_timestamp())
            RETURNING id_hash""", (model,ident))
        if not cur.fetchone():
            raise ValueError("already consumed or missing")
        return None
    if op == "destroy":
        cur.execute(f"DELETE FROM {TABLE} WHERE model=%s AND id_hash=%s", (model,ident))
        return None
    if op == "prune":
        cur.execute(f"DELETE FROM {TABLE} WHERE expires_at<=clock_timestamp()")
        cur.execute(f"DELETE FROM {REVOKED} WHERE expires_at<=clock_timestamp()")
        return None
    raise ValueError("unknown operation")


def main():
    global STAGE
    raw = sys.stdin.buffer.read(MAX_REQUEST+1)
    if len(raw)>MAX_REQUEST:
        raise ValueError("too large")
    doc = json.loads(raw)
    STAGE = "DSN"
    dsn = os.environ["IELTS_OIDC_PG_DSN"]
    params = conninfo_to_dict(dsn)
    if params.get("user") not in (ROLE, ROLE + ".lltwknjrtxqmsosmjuwv") or params.get("sslmode") != "verify-full" or not params.get("sslrootcert") or not params.get("host") or params.get("service") or params.get("options"):
        raise ValueError("restricted TLS connection required")
    STAGE = "CA_FILE"
    if not os.path.isfile(params["sslrootcert"]) or not os.access(params["sslrootcert"], os.R_OK):
        raise ValueError("CA_FILE_UNREADABLE")
    STAGE = "CONNECT"
    with psycopg.connect(dsn, connect_timeout=5, application_name="ielts_cloud_oidc") as conn:
        STAGE = "ROLE_CHECK"
        with conn.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout = '5s'")
            cur.execute("""SELECT current_user,session_user,r.rolsuper,r.rolbypassrls,
                r.rolcreaterole,r.rolcreatedb,pg_stat_ssl.ssl
                FROM pg_roles r JOIN pg_stat_ssl ON pid=pg_backend_pid() WHERE rolname=current_user""")
            if cur.fetchone() != (ROLE,ROLE,False,False,False,False,True):
                raise ValueError("runtime role denied")
            STAGE = "QUERY"
            result = execute(cur,doc)
    print(json.dumps(result,separators=(",",":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Fixed stage and SQLSTATE only, never exception messages or connection details.
        state = getattr(exc, "sqlstate", None)
        state = state if isinstance(state, str) and re.fullmatch(r"[A-Z0-9]{5}", state) else "NONE"
        if STAGE == "CONNECT":
            msg = str(exc).lower()
            if any(x in msg for x in ("password authentication failed", "authentication failed", "wrong password", "invalid password")):
                STAGE = "PASSWORD"
            elif any(x in msg for x in ("tenant or user not found", "role does not exist", "user not found")):
                STAGE = "POOLER_USER"
            elif any(x in msg for x in ("certificate", "ssl error", "tls error", "sslmode")):
                STAGE = "TLS"
            elif any(x in msg for x in ("timeout", "timed out", "network is unreachable", "connection refused", "no route to host", "could not translate host", "name or service not known")):
                STAGE = "NETWORK"
            elif "connection limit" in msg or "too many connections" in msg:
                STAGE = "LIMIT"
        print("OIDC_STORAGE_OPERATION_DENIED_" + STAGE + "_" + state,file=sys.stderr)
        sys.exit(1)
