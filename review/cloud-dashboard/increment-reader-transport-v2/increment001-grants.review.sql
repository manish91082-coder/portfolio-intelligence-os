-- Independent owner-reviewed final metadata-only grant. No body or raw table grant.
DO $grant$
BEGIN
 IF current_user<>session_user OR current_user<>(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
 OR current_user<>(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_increment.manifest'::regclass)
 OR (SELECT count(*) FROM p34_increment.manifest)<>1
 OR (SELECT count(*) FROM p34_increment.verified_visible_nodes)<>(SELECT version_count FROM p34_increment.manifest)
 OR NOT EXISTS(SELECT 1 FROM p34_increment.manifest m JOIN p34.runtime_identity i ON i.singleton=m.singleton AND i.source_sha256=m.source_archive_sha256 AND i.project_id=m.source_project_id)
 OR NOT EXISTS(SELECT 1 FROM pg_roles r WHERE rolname='p34_dashboard_reader' AND NOT (rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls OR rolinherit) AND NOT EXISTS(SELECT 1 FROM pg_auth_members a WHERE a.member=r.oid))
 OR EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='p34_increment' AND c.relkind IN ('r','p','v','m','f') AND has_table_privilege('p34_dashboard_reader',c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
 THEN RAISE EXCEPTION 'increment metadata grant denied';END IF;
END $grant$;
GRANT USAGE ON SCHEMA p34_increment TO p34_dashboard_reader;
GRANT EXECUTE ON FUNCTION p34_increment.reader_metadata_summary(text),p34_increment.reader_metadata_page(text,text,text,text,int) TO p34_dashboard_reader;
