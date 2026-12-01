-- Cloud OAuth adapter storage candidate. Apply only to an isolated test database
-- before hosted qualification. No learner-state or existing Auth changes.
BEGIN;
CREATE ROLE ielts_cloud_oidc NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE SCHEMA ielts_cloud_oidc_private;
REVOKE ALL ON SCHEMA ielts_cloud_oidc_private FROM PUBLIC;
CREATE TABLE ielts_cloud_oidc_private.artifact (
  model text NOT NULL CHECK (model ~ '^[A-Za-z][A-Za-z0-9]{0,63}$'),
  id_hash text NOT NULL CHECK (id_hash ~ '^[0-9a-f]{64}$'),
  uid_hash text CHECK (uid_hash ~ '^[0-9a-f]{64}$'),
  code_hash text CHECK (code_hash ~ '^[0-9a-f]{64}$'),
  grant_hash text CHECK (grant_hash ~ '^[0-9a-f]{64}$'),
  sealed text NOT NULL CHECK (length(sealed) BETWEEN 1 AND 262144),
  expires_at timestamptz NOT NULL,
  consumed_at bigint,
  PRIMARY KEY (model,id_hash)
);
CREATE INDEX ON ielts_cloud_oidc_private.artifact (model,uid_hash);
CREATE INDEX ON ielts_cloud_oidc_private.artifact (model,code_hash);
CREATE INDEX ON ielts_cloud_oidc_private.artifact (grant_hash);
CREATE INDEX ON ielts_cloud_oidc_private.artifact (expires_at);
CREATE TABLE ielts_cloud_oidc_private.revoked (
  grant_hash text PRIMARY KEY CHECK (grant_hash ~ '^[0-9a-f]{64}$'),
  expires_at timestamptz NOT NULL
);
REVOKE ALL ON ALL TABLES IN SCHEMA ielts_cloud_oidc_private FROM PUBLIC;
GRANT USAGE ON SCHEMA ielts_cloud_oidc_private TO ielts_cloud_oidc;
GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA ielts_cloud_oidc_private TO ielts_cloud_oidc;
ALTER TABLE ielts_cloud_oidc_private.artifact ENABLE ROW LEVEL SECURITY;
ALTER TABLE ielts_cloud_oidc_private.artifact FORCE ROW LEVEL SECURITY;
CREATE POLICY adapter_only ON ielts_cloud_oidc_private.artifact FOR ALL TO ielts_cloud_oidc USING (true) WITH CHECK (true);
ALTER TABLE ielts_cloud_oidc_private.revoked ENABLE ROW LEVEL SECURITY;
ALTER TABLE ielts_cloud_oidc_private.revoked FORCE ROW LEVEL SECURITY;
CREATE POLICY adapter_only ON ielts_cloud_oidc_private.revoked FOR ALL TO ielts_cloud_oidc USING (true) WITH CHECK (true);
COMMIT;
