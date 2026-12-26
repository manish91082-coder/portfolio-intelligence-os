-- Reviewed role DDL body. Never run on live database without independently approved change.
-- Caller MUST supply transaction + review + decision; proposal below always rolls back.
DO $$ BEGIN
 IF current_database()<>'portfolio' THEN RAISE EXCEPTION 'wrong P34 database'; END IF;
 IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='p34_dashboard_reader') THEN RAISE EXCEPTION 'role already exists; do not adopt unknown role'; END IF;
 IF (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
     WHERE n.nspname='p34' AND c.relkind IN ('r','p')
       AND c.relname IN ('conversations','messages','project_registry','import_receipts','runtime_identity'))<>5
 THEN RAISE EXCEPTION 'exact P34 source schema missing'; END IF;
END $$;
CREATE ROLE p34_dashboard_reader NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 3;
GRANT CONNECT ON DATABASE portfolio TO p34_dashboard_reader;
GRANT USAGE ON SCHEMA p34 TO p34_dashboard_reader;
GRANT SELECT ON p34.conversations,p34.messages,p34.project_registry,p34.import_receipts,p34.runtime_identity TO p34_dashboard_reader;
ALTER ROLE p34_dashboard_reader IN DATABASE portfolio SET default_transaction_read_only=on;
ALTER ROLE p34_dashboard_reader IN DATABASE portfolio SET statement_timeout='3s';
ALTER ROLE p34_dashboard_reader IN DATABASE portfolio SET search_path=pg_catalog;
