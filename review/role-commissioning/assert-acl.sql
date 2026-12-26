-- Exact effective ACL assertion; supports NOLOGIN during rehearsal only.
DO $$
DECLARE reader pg_roles%ROWTYPE; wanted oid[]; default_config text[];
BEGIN
 SELECT * INTO STRICT reader FROM pg_roles WHERE rolname='p34_dashboard_reader';
 IF reader.rolcanlogin OR reader.rolsuper OR reader.rolcreaterole OR reader.rolcreatedb OR reader.rolreplication OR reader.rolbypassrls OR reader.rolinherit OR reader.rolconnlimit<>3 THEN RAISE EXCEPTION 'unsafe role flags'; END IF;
 IF EXISTS(SELECT 1 FROM pg_auth_members WHERE member=reader.oid) OR EXISTS(SELECT 1 FROM pg_auth_members WHERE roleid=reader.oid AND NOT(member=(SELECT oid FROM pg_roles WHERE rolname=current_user) AND admin_option AND NOT inherit_option AND NOT set_option)) THEN RAISE EXCEPTION 'unexpected role membership'; END IF;
 IF EXISTS(SELECT 1 FROM pg_database WHERE datdba=reader.oid) OR EXISTS(SELECT 1 FROM pg_namespace WHERE nspowner=reader.oid) OR EXISTS(SELECT 1 FROM pg_class WHERE relowner=reader.oid) OR EXISTS(SELECT 1 FROM pg_proc WHERE proowner=reader.oid) THEN RAISE EXCEPTION 'unexpected object ownership'; END IF;
 IF NOT has_database_privilege(reader.oid,current_database(),'CONNECT') OR has_database_privilege(reader.oid,current_database(),'CREATE') OR NOT has_schema_privilege(reader.oid,'p34','USAGE') OR EXISTS(SELECT 1 FROM pg_namespace WHERE nspname NOT LIKE 'pg_%' AND has_schema_privilege(reader.oid,oid,'CREATE')) THEN RAISE EXCEPTION 'unsafe database or schema privilege'; END IF;
 SELECT array_agg(c.oid) INTO wanted FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='p34' AND c.relkind IN ('r','p') AND c.relname IN ('conversations','messages','project_registry','import_receipts','runtime_identity');
 IF cardinality(wanted) IS DISTINCT FROM 5 THEN RAISE EXCEPTION 'target table count'; END IF;
 IF EXISTS(SELECT 1 FROM unnest(wanted) AS w(oid) WHERE NOT has_table_privilege(reader.oid,w.oid,'SELECT') OR has_table_privilege(reader.oid,w.oid,'SELECT WITH GRANT OPTION,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') OR has_any_column_privilege(reader.oid,w.oid,'INSERT,UPDATE,REFERENCES')) THEN RAISE EXCEPTION 'target absent or excessive privilege'; END IF;
 IF EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname NOT LIKE 'pg_%' AND NOT(c.oid=ANY(wanted)) AND CASE WHEN c.relkind IN ('r','p','v','m','f') THEN (has_table_privilege(reader.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') OR has_any_column_privilege(reader.oid,c.oid,'SELECT,INSERT,UPDATE,REFERENCES')) ELSE false END) THEN RAISE EXCEPTION 'unexpected relation or column privilege'; END IF;
 IF EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname NOT LIKE 'pg_%' AND CASE WHEN c.relkind='S' THEN has_sequence_privilege(reader.oid,c.oid,'USAGE,SELECT,UPDATE') ELSE false END) THEN RAISE EXCEPTION 'unexpected sequence privilege'; END IF;
 IF EXISTS(SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname NOT LIKE 'pg_%' AND p.prosecdef AND has_schema_privilege(reader.oid,n.oid,'USAGE') AND has_function_privilege(reader.oid,p.oid,'EXECUTE')) THEN RAISE EXCEPTION 'unexpected security definer access'; END IF;
 SELECT setconfig INTO STRICT default_config FROM pg_db_role_setting WHERE setrole=reader.oid AND setdatabase=(SELECT oid FROM pg_database WHERE datname=current_database());
 IF NOT default_config @> ARRAY['default_transaction_read_only=on','statement_timeout=3s','search_path=pg_catalog'] OR cardinality(default_config)<>3 THEN RAISE EXCEPTION 'incorrect role defaults'; END IF;
 -- PUBLIC CONNECT/TEMP and public-schema USAGE are inherited union semantics.
 -- We do not alter them globally on shared databases. Persistent DDL remains denied.
 RAISE NOTICE 'PASS exact five SELECT, no write, column, sequence, ownership, membership, persistent DDL or non-system definer access';
END $$;
