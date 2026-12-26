\set ON_ERROR_STOP on
-- Review-only transactional rehearsal; no durable role, no password or LOGIN.
BEGIN;
\ir role-body.sql
\ir assert-acl.sql
ROLLBACK;
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='p34_dashboard_reader') THEN RAISE EXCEPTION 'rollback did not remove role'; END IF;
END $$;
