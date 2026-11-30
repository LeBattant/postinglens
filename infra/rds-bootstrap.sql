-- One-time setup of the RDS database, run as the master user before the first migration
-- (infra/README.md, step 3; ADR-023). psql substitutes :'app_password' from `-v app_password=...`.
--
-- The vector extension is created here because creating extensions may need more than the app
-- role is given; the initial migration's CREATE EXTENSION IF NOT EXISTS then does nothing.

CREATE EXTENSION IF NOT EXISTS vector;

-- The role the API and the migrations use. Not rds_superuser: it can connect, and create and
-- own tables in the public schema, nothing more.
CREATE ROLE postinglens_app LOGIN PASSWORD :'app_password';
GRANT CONNECT, TEMPORARY ON DATABASE postinglens TO postinglens_app;
GRANT USAGE, CREATE ON SCHEMA public TO postinglens_app;
