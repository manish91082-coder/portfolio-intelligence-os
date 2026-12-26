-- REVIEW ONLY. No live grant or runtime/owner admission. No raw locator, bytes, file name or user IDs.
CREATE SCHEMA p34_attachment_review;
REVOKE ALL ON SCHEMA p34_attachment_review FROM PUBLIC;
SET LOCAL search_path=pg_catalog;
CREATE DOMAIN p34_attachment_review.digest AS text CHECK(VALUE ~ '^[a-f0-9]{64}$');
CREATE TABLE p34_attachment_review.snapshot(
 snapshot_sha p34_attachment_review.digest PRIMARY KEY,
 archive_sha p34_attachment_review.digest NOT NULL, report_sha p34_attachment_review.digest NOT NULL,
 private_index_sha p34_attachment_review.digest NOT NULL,
 runtime_source_sha p34_attachment_review.digest NOT NULL,
 runtime_project text NOT NULL CHECK(length(runtime_project) BETWEEN 1 AND 100),
 UNIQUE(archive_sha,report_sha,private_index_sha));
CREATE TABLE p34_attachment_review.blob(
 snapshot_sha p34_attachment_review.digest REFERENCES p34_attachment_review.snapshot,
 blob_sha p34_attachment_review.digest, byte_size bigint NOT NULL CHECK(byte_size>=0),
 PRIMARY KEY(snapshot_sha,blob_sha));
CREATE TABLE p34_attachment_review.locator(
 snapshot_sha p34_attachment_review.digest, locator_sha p34_attachment_review.digest,
 blob_sha p34_attachment_review.digest NOT NULL, crc32 text NOT NULL CHECK(crc32 ~ '^[0-9a-f]{8}$'),
 prefix_kind text NOT NULL CHECK(prefix_kind IN ('JPEG','PNG','WEBP','PDF','ZIP_CONTAINER','RAR','ISO_BMFF','WAV','UTF8_BOM_PREFIX','UTF8_LIKE_PREFIX','UNKNOWN')),
 filename_map boolean NOT NULL, library_file boolean NOT NULL,
 PRIMARY KEY(snapshot_sha,locator_sha), FOREIGN KEY(snapshot_sha,blob_sha) REFERENCES p34_attachment_review.blob,
 CHECK(filename_map OR library_file));
CREATE TABLE p34_attachment_review.library_record(
 snapshot_sha p34_attachment_review.digest REFERENCES p34_attachment_review.snapshot,
 library_sha p34_attachment_review.digest, locator_sha p34_attachment_review.digest,
 origin_pair_sha p34_attachment_review.digest, origin_state text NOT NULL CHECK(origin_state IN ('EXACT_PAIR','CONVERSATION_ONLY','NO_EXACT_PAIR')),
 PRIMARY KEY(snapshot_sha,library_sha), FOREIGN KEY(snapshot_sha,locator_sha) REFERENCES p34_attachment_review.locator,
 CHECK((origin_state='EXACT_PAIR')=(origin_pair_sha IS NOT NULL)));
CREATE TABLE p34_attachment_review.source_ref(
 snapshot_sha p34_attachment_review.digest REFERENCES p34_attachment_review.snapshot,
 ref_sha p34_attachment_review.digest, conversation_sha p34_attachment_review.digest NOT NULL,
 node_sha p34_attachment_review.digest NOT NULL, pointer_sha p34_attachment_review.digest NOT NULL,
 state text NOT NULL CHECK(state IN ('EXACT_LOCATOR','UNRESOLVED','CONFLICT')),
 locator_sha p34_attachment_review.digest,
 PRIMARY KEY(snapshot_sha,ref_sha), FOREIGN KEY(snapshot_sha,locator_sha) REFERENCES p34_attachment_review.locator,
 CHECK((state='EXACT_LOCATOR')=(locator_sha IS NOT NULL)));
CREATE INDEX ON p34_attachment_review.source_ref(snapshot_sha,conversation_sha,ref_sha);
-- Explicit independent attachment scope approval; no automatic attachment assignment even with approved conversation.
CREATE TABLE p34_attachment_review.project_link(
 snapshot_sha p34_attachment_review.digest, project_id text CHECK(project_id ~ '^P([0-2][0-9]|3[0-4])$'),
 ref_sha p34_attachment_review.digest, mapping_manifest_sha p34_attachment_review.digest NOT NULL,
 mapping_decision_sha p34_attachment_review.digest NOT NULL, attachment_review_sha p34_attachment_review.digest NOT NULL,
 PRIMARY KEY(snapshot_sha,project_id,ref_sha), FOREIGN KEY(snapshot_sha,ref_sha) REFERENCES p34_attachment_review.source_ref);
-- Admission is separate, exact row set and runtime identity checked by owner. Until then projection returns no data.
CREATE TABLE p34_attachment_review.admission(
 snapshot_sha p34_attachment_review.digest PRIMARY KEY REFERENCES p34_attachment_review.snapshot,
 verified_rowset_sha p34_attachment_review.digest NOT NULL, blob_count bigint NOT NULL CHECK(blob_count>=0),
 locator_count bigint NOT NULL CHECK(locator_count>=0), library_count bigint NOT NULL CHECK(library_count>=0),
 ref_count bigint NOT NULL CHECK(ref_count>=0), review_receipt_sha p34_attachment_review.digest NOT NULL);
CREATE FUNCTION p34_attachment_review.owner_only() RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT current_user=session_user AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_attachment_review.snapshot'::regclass)
 AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
$$;
CREATE FUNCTION p34_attachment_review.guard_immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF TG_OP<>'INSERT' THEN RAISE EXCEPTION 'immutable attachment metadata'; END IF;
 IF NOT p34_attachment_review.owner_only() OR EXISTS(SELECT 1 FROM p34_attachment_review.admission a WHERE a.snapshot_sha=NEW.snapshot_sha) THEN RAISE EXCEPTION 'attachment metadata sealed or owner mismatch'; END IF;
 RETURN NEW;
END $$;
-- Deterministic ordered PG-jsonb rowset digest; independent source comparison is still required.
CREATE FUNCTION p34_attachment_review.rowset_sha(s p34_attachment_review.digest) RETURNS p34_attachment_review.digest LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT encode(sha256(convert_to(jsonb_build_object(
 'snapshot',(SELECT to_jsonb(t) FROM p34_attachment_review.snapshot t WHERE snapshot_sha=s),
 'blobs',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY blob_sha),'[]'::jsonb) FROM p34_attachment_review.blob t WHERE snapshot_sha=s),
 'locators',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY locator_sha),'[]'::jsonb) FROM p34_attachment_review.locator t WHERE snapshot_sha=s),
 'library',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY library_sha),'[]'::jsonb) FROM p34_attachment_review.library_record t WHERE snapshot_sha=s),
 'refs',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY ref_sha),'[]'::jsonb) FROM p34_attachment_review.source_ref t WHERE snapshot_sha=s),
 'project_links',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY project_id,ref_sha),'[]'::jsonb) FROM p34_attachment_review.project_link t WHERE snapshot_sha=s)
 )::text,'UTF8')),'hex')::p34_attachment_review.digest
$$;
CREATE FUNCTION p34_attachment_review.guard_admission() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF TG_OP<>'INSERT' THEN RAISE EXCEPTION 'immutable attachment admission'; END IF;
 IF NOT p34_attachment_review.owner_only() OR current_setting('transaction_isolation')<>'serializable'
 OR NOT EXISTS(SELECT 1 FROM p34_attachment_review.snapshot s JOIN p34.runtime_identity i ON i.singleton AND i.project_id=s.runtime_project AND i.source_sha256=s.runtime_source_sha WHERE s.snapshot_sha=NEW.snapshot_sha)
 OR NEW.verified_rowset_sha<>p34_attachment_review.rowset_sha(NEW.snapshot_sha)
 OR NEW.blob_count<>(SELECT count(*) FROM p34_attachment_review.blob WHERE snapshot_sha=NEW.snapshot_sha)
 OR NEW.locator_count<>(SELECT count(*) FROM p34_attachment_review.locator WHERE snapshot_sha=NEW.snapshot_sha)
 OR NEW.library_count<>(SELECT count(*) FROM p34_attachment_review.library_record WHERE snapshot_sha=NEW.snapshot_sha)
 OR NEW.ref_count<>(SELECT count(*) FROM p34_attachment_review.source_ref WHERE snapshot_sha=NEW.snapshot_sha)
 THEN RAISE EXCEPTION 'attachment identity/count/admission mismatch'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER snapshot_immutable BEFORE INSERT OR UPDATE OR DELETE ON p34_attachment_review.snapshot FOR EACH ROW EXECUTE FUNCTION p34_attachment_review.guard_immutable();
CREATE TRIGGER blob_immutable BEFORE INSERT OR UPDATE OR DELETE ON p34_attachment_review.blob FOR EACH ROW EXECUTE FUNCTION p34_attachment_review.guard_immutable();
CREATE TRIGGER locator_immutable BEFORE INSERT OR UPDATE OR DELETE ON p34_attachment_review.locator FOR EACH ROW EXECUTE FUNCTION p34_attachment_review.guard_immutable();
CREATE TRIGGER library_immutable BEFORE INSERT OR UPDATE OR DELETE ON p34_attachment_review.library_record FOR EACH ROW EXECUTE FUNCTION p34_attachment_review.guard_immutable();
CREATE TRIGGER ref_immutable BEFORE INSERT OR UPDATE OR DELETE ON p34_attachment_review.source_ref FOR EACH ROW EXECUTE FUNCTION p34_attachment_review.guard_immutable();
CREATE TRIGGER project_immutable BEFORE INSERT OR UPDATE OR DELETE ON p34_attachment_review.project_link FOR EACH ROW EXECUTE FUNCTION p34_attachment_review.guard_immutable();
CREATE TRIGGER admission_immutable BEFORE INSERT OR UPDATE OR DELETE ON p34_attachment_review.admission FOR EACH ROW EXECUTE FUNCTION p34_attachment_review.guard_admission();
-- No accidental truncate path around row-level immutability. Trusted owner DDL remains outside this review.
DO $truncate_block$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['snapshot','blob','locator','library_record','source_ref','project_link','admission']
 LOOP
  EXECUTE format('CREATE TRIGGER no_truncate BEFORE TRUNCATE ON p34_attachment_review.%I FOR EACH STATEMENT EXECUTE FUNCTION p34_attachment_review.guard_immutable()',t);
 END LOOP;
END $truncate_block$;
CREATE FUNCTION p34_attachment_review.is_admitted(s p34_attachment_review.digest) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT p34_attachment_review.owner_only() AND EXISTS(SELECT 1 FROM p34_attachment_review.admission a JOIN p34_attachment_review.snapshot v USING(snapshot_sha) JOIN p34.runtime_identity i ON i.singleton AND i.project_id=v.runtime_project AND i.source_sha256=v.runtime_source_sha WHERE a.snapshot_sha=s)
$$;
CREATE FUNCTION p34_attachment_review.summary(s p34_attachment_review.digest)
 RETURNS TABLE(blobs bigint,locators bigint,library_rows bigint,library_unmatched bigint,exact_refs bigint,unresolved_refs bigint,conflict_refs bigint)
 LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT a.blob_count,a.locator_count,a.library_count,
 (SELECT count(*) FROM p34_attachment_review.library_record l WHERE l.snapshot_sha=s AND l.locator_sha IS NULL),
 (SELECT count(*) FROM p34_attachment_review.source_ref r WHERE r.snapshot_sha=s AND r.state='EXACT_LOCATOR'),
 (SELECT count(*) FROM p34_attachment_review.source_ref r WHERE r.snapshot_sha=s AND r.state='UNRESOLVED'),
 (SELECT count(*) FROM p34_attachment_review.source_ref r WHERE r.snapshot_sha=s AND r.state='CONFLICT')
 FROM p34_attachment_review.admission a WHERE a.snapshot_sha=s AND p34_attachment_review.is_admitted(s)
$$;
CREATE FUNCTION p34_attachment_review.conversation_page(s p34_attachment_review.digest,c p34_attachment_review.digest,after_sha p34_attachment_review.digest DEFAULT NULL,page_size integer DEFAULT 30)
 RETURNS TABLE(ref_sha p34_attachment_review.digest,link_state text,prefix_kind text,bytes bigint)
 LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT r.ref_sha,r.state,l.prefix_kind,b.byte_size FROM p34_attachment_review.source_ref r
 LEFT JOIN p34_attachment_review.locator l USING(snapshot_sha,locator_sha)
 LEFT JOIN p34_attachment_review.blob b USING(snapshot_sha,blob_sha)
 WHERE p34_attachment_review.is_admitted(s) AND r.snapshot_sha=s AND r.conversation_sha=c AND (after_sha IS NULL OR r.ref_sha>after_sha)
 AND page_size BETWEEN 1 AND 100 ORDER BY r.ref_sha LIMIT CASE WHEN page_size BETWEEN 1 AND 100 THEN page_size ELSE 0 END
$$;
-- Dynamic live scope is *not* granted. Depends on exact previously reviewed evidence schema; missing dependency fails closed.
CREATE FUNCTION p34_attachment_review.project_page(s p34_attachment_review.digest,p text,after_sha p34_attachment_review.digest DEFAULT NULL,page_size integer DEFAULT 30)
 RETURNS TABLE(ref_sha p34_attachment_review.digest,link_state text,prefix_kind text,bytes bigint)
 LANGUAGE plpgsql STABLE SET search_path=pg_catalog AS $$
BEGIN
 IF NOT p34_attachment_review.is_admitted(s) OR p !~ '^P([0-2][0-9]|3[0-4])$' OR page_size NOT BETWEEN 1 AND 100 THEN RETURN; END IF;
 RETURN QUERY SELECT DISTINCT r.ref_sha,r.state,l.prefix_kind,b.byte_size FROM p34_attachment_review.project_link k
 JOIN p34_attachment_review.source_ref r USING(snapshot_sha,ref_sha)
 JOIN p34_attachment_review.snapshot v USING(snapshot_sha)
 JOIN p34_project_evidence.manifest m ON m.singleton AND m.mapping_manifest_sha256=k.mapping_manifest_sha AND m.source_archive_sha256=v.runtime_source_sha AND m.source_project_id=v.runtime_project
 JOIN p34_project_evidence.approved_nodes n ON n.project_id=k.project_id AND n.decision_sha256=k.mapping_decision_sha
 AND encode(sha256(convert_to(n.conversation_id,'UTF8')),'hex')=r.conversation_sha
 AND encode(sha256(convert_to(n.node_id,'UTF8')),'hex')=r.node_sha
 LEFT JOIN p34_attachment_review.locator l USING(snapshot_sha,locator_sha)
 LEFT JOIN p34_attachment_review.blob b USING(snapshot_sha,blob_sha)
 WHERE k.snapshot_sha=s AND k.project_id=p AND (after_sha IS NULL OR r.ref_sha>after_sha)
 ORDER BY r.ref_sha LIMIT page_size;
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA p34_attachment_review FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p34_attachment_review FROM PUBLIC;
