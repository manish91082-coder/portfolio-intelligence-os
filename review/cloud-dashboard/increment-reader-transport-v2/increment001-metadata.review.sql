-- Reviewed successor to body-exposing grant; do not execute old grants.review.sql unchanged.
CREATE FUNCTION p34_increment.reader_metadata_context(f text) RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
 SELECT session_user='p34_dashboard_reader' AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
 AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_increment.manifest'::regclass)
 AND EXISTS(SELECT 1 FROM p34_increment.manifest m JOIN p34.runtime_identity i ON i.singleton=m.singleton AND i.project_id=m.source_project_id AND i.source_sha256=m.source_archive_sha256
 WHERE m.singleton AND m.increment_fixture_sha256=f
 AND m.version_count=(SELECT count(*) FROM p34_increment.verified_visible_nodes)
 AND m.capture_count=(SELECT count(*) FROM p34_increment.admitted_capture))
$$;
CREATE FUNCTION p34_increment.reader_metadata_summary(f text)
 RETURNS TABLE(captures bigint,stable_messages bigint,visible_versions bigint,truncated_versions bigint)
 LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
 SELECT count(DISTINCT n.capture_id),count(DISTINCT (n.conversation_id,n.message_id)),count(*),count(*) FILTER(WHERE n.connector_truncated)
 FROM p34_increment.verified_visible_nodes n WHERE p34_increment.reader_metadata_context(f)
 HAVING p34_increment.reader_metadata_context(f)
$$;
CREATE FUNCTION p34_increment.reader_metadata_page(f text,c text,after_message text DEFAULT NULL,after_version text DEFAULT NULL,lim int DEFAULT 30)
 RETURNS TABLE(message_id text,observed_version_sha256 text,author_role text,source_created_at_ms bigint,representation text,connector_truncated boolean,body_utf8_bytes integer)
 LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
 SELECT n.message_id,n.observed_version_sha256,n.author_role,n.source_created_at_ms,n.representation,n.connector_truncated,n.body_utf8_bytes
 FROM p34_increment.verified_visible_nodes n
 WHERE p34_increment.reader_metadata_context(f) AND n.conversation_id=c AND lim BETWEEN 1 AND 100
 AND ((after_message IS NULL AND after_version IS NULL) OR ((n.message_id,n.observed_version_sha256)>(after_message,after_version)))
 ORDER BY n.message_id,n.observed_version_sha256 LIMIT CASE WHEN lim BETWEEN 1 AND 100 THEN lim ELSE 0 END
$$;
REVOKE ALL ON FUNCTION p34_increment.reader_metadata_context(text),p34_increment.reader_metadata_summary(text),p34_increment.reader_metadata_page(text,text,text,text,int) FROM PUBLIC;
