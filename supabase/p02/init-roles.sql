\set ON_ERROR_STOP on
\getenv auth_password P02_AUTH_DB_PASSWORD
\getenv rest_password P02_REST_DB_PASSWORD
alter role supabase_auth_admin password :'auth_password';
alter role authenticator password :'rest_password';
