-- REVIEW ONLY, independent owner execution after exact sealed source and actual private owner-authenticated app check.
DO $grant$
BEGIN
 IF current_user<>session_user OR NOT p34_attachment_review.owner_only()
 OR NOT EXISTS(SELECT 1 FROM pg_roles r WHERE rolname='p34_dashboard_reader' AND NOT (rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls OR rolinherit) AND NOT EXISTS(SELECT 1 FROM pg_auth_members a WHERE a.member=r.oid))
 OR (SELECT count(*) FROM p34_attachment_review.reader_admission WHERE singleton AND enabled)<>1
 OR NOT EXISTS(SELECT 1 FROM p34_attachment_review.reader_admission r JOIN p34_attachment_review.admission a USING(snapshot_sha) JOIN p34_attachment_review.snapshot v USING(snapshot_sha)
 JOIN p34.runtime_identity i ON i.singleton AND i.project_id=v.runtime_project AND i.source_sha256=v.runtime_source_sha
 WHERE r.singleton AND r.enabled AND r.exact_rowset_sha=a.verified_rowset_sha)
 OR EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='p34_attachment_review' AND c.relkind IN ('r','v','m','p') AND has_table_privilege('p34_dashboard_reader',c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
 THEN RAISE EXCEPTION 'attachment reader admission denied'; END IF;
END $grant$;
GRANT USAGE ON SCHEMA p34_attachment_review TO p34_dashboard_reader;
GRANT EXECUTE ON FUNCTION p34_attachment_review.reader_summary(p34_attachment_review.digest),
 p34_attachment_review.reader_conversation_page(p34_attachment_review.digest,p34_attachment_review.digest,p34_attachment_review.digest,integer) TO p34_dashboard_reader;
-- No table/view SELECT, no raw functions, no context function grant. Revocation: disable reader_admission, then revoke two EXECUTE + schema USAGE.
