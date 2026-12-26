\set ON_ERROR_STOP on
-- Synthetic fixture; execute ONLY in newly initialized disposable cluster.
CREATE ROLE fixture_owner NOLOGIN;
CREATE SCHEMA p34 AUTHORIZATION fixture_owner;
CREATE SCHEMA private_other AUTHORIZATION fixture_owner;
SET ROLE fixture_owner;
CREATE TABLE p34.conversations(id int);
CREATE TABLE p34.messages(id int);
CREATE TABLE p34.project_registry(id int);
CREATE TABLE p34.import_receipts(id int);
CREATE TABLE p34.runtime_identity(id int);
CREATE TABLE p34.unrelated(id int);
CREATE TABLE private_other.hidden(id int);
CREATE SEQUENCE p34.hidden_seq;
CREATE FUNCTION p34.hidden_fn() RETURNS int LANGUAGE sql SECURITY DEFINER AS 'SELECT 1';
REVOKE EXECUTE ON FUNCTION p34.hidden_fn() FROM PUBLIC;
INSERT INTO p34.conversations VALUES(1);
INSERT INTO p34.messages VALUES(1),(2);
INSERT INTO p34.project_registry VALUES(1);
INSERT INTO p34.import_receipts VALUES(1);
INSERT INTO p34.runtime_identity VALUES(1);
RESET ROLE;
BEGIN;
\ir role-body.sql
\ir assert-acl.sql
SET SESSION AUTHORIZATION p34_dashboard_reader;
DO $$
DECLARE counts int[]; q text;
BEGIN
 SELECT ARRAY[(SELECT count(*) FROM p34.conversations),(SELECT count(*) FROM p34.messages),(SELECT count(*) FROM p34.project_registry),(SELECT count(*) FROM p34.import_receipts),(SELECT count(*) FROM p34.runtime_identity)] INTO counts;
 IF counts<>ARRAY[1,2,1,1,1] THEN RAISE EXCEPTION 'fixture count mismatch'; END IF;
 FOREACH q IN ARRAY ARRAY[
 'INSERT INTO p34.messages VALUES(3)','UPDATE p34.messages SET id=3','DELETE FROM p34.messages','TRUNCATE p34.messages',
 'SELECT * FROM p34.unrelated','SELECT * FROM private_other.hidden','SELECT nextval(''p34.hidden_seq'')','SELECT p34.hidden_fn()',
 'ALTER TABLE p34.messages ADD COLUMN unauthorized int','CREATE TABLE p34.denied(id int)','CREATE TABLE public.denied(id int)','CREATE SCHEMA denied',
 'CREATE ROLE denied','SET ROLE fixture_owner','ALTER TABLE p34.messages OWNER TO p34_dashboard_reader'
 ] LOOP
  BEGIN EXECUTE q; RAISE EXCEPTION 'unexpectedly allowed: %',q;
  EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 END LOOP;
 RAISE NOTICE 'PASS actual session-authorization count-only + 15 negative authorizations';
END $$;
RESET SESSION AUTHORIZATION;
-- A column-only PUBLIC grant must close the ACL assertion; exercise guard without weakening.
GRANT SELECT(id) ON p34.unrelated TO PUBLIC;
SAVEPOINT unsafe_acl;
\set ON_ERROR_STOP off
\ir assert-acl.sql
\if :ERROR
\echo PASS unexpected column grant detected
\else
\echo FAIL unsafe ACL accepted
\set ON_ERROR_STOP on
SELECT 1/0;
\endif
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT unsafe_acl;
REVOKE SELECT(id) ON p34.unrelated FROM PUBLIC;
\ir assert-acl.sql
ROLLBACK;
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='p34_dashboard_reader') THEN RAISE EXCEPTION 'reader survived rollback'; END IF;
 IF (SELECT count(*) FROM p34.messages)<>2 OR to_regclass('p34.denied') IS NOT NULL OR to_regclass('public.denied') IS NOT NULL OR to_regnamespace('denied') IS NOT NULL OR EXISTS(SELECT 1 FROM pg_roles WHERE rolname='denied') THEN RAISE EXCEPTION 'synthetic state drift'; END IF;
 RAISE NOTICE 'PASS rollback removed reviewed role and preserved fixture';
END $$;
