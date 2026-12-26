-- New separately reviewed read projection, no grant or activation. Depends on frozen attachment schema.
CREATE TABLE p34_attachment_review.reader_admission(
 singleton boolean PRIMARY KEY CHECK(singleton),
 snapshot_sha p34_attachment_review.digest UNIQUE NOT NULL REFERENCES p34_attachment_review.admission,
 exact_rowset_sha p34_attachment_review.digest NOT NULL,
 owner_review_sha p34_attachment_review.digest NOT NULL,
 enabled boolean NOT NULL DEFAULT false
);
REVOKE ALL ON p34_attachment_review.reader_admission FROM PUBLIC;
CREATE FUNCTION p34_attachment_review.reader_context(s p34_attachment_review.digest) RETURNS boolean
 LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
 SELECT session_user='p34_dashboard_reader'
 AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_attachment_review.snapshot'::regclass)
 AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
 AND EXISTS(SELECT 1 FROM p34_attachment_review.reader_admission r
 JOIN p34_attachment_review.admission a USING(snapshot_sha)
 JOIN p34_attachment_review.snapshot v USING(snapshot_sha)
 JOIN p34.runtime_identity i ON i.singleton AND i.project_id=v.runtime_project AND i.source_sha256=v.runtime_source_sha
 WHERE r.singleton AND r.enabled AND r.snapshot_sha=s AND r.exact_rowset_sha=a.verified_rowset_sha)
$$;
CREATE FUNCTION p34_attachment_review.reader_summary(s p34_attachment_review.digest)
 RETURNS TABLE(blobs bigint,locators bigint,library_rows bigint,library_unmatched bigint,exact_refs bigint,unresolved_refs bigint,conflict_refs bigint)
 LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
 SELECT a.blob_count,a.locator_count,a.library_count,
 (SELECT count(*) FROM p34_attachment_review.library_record l WHERE l.snapshot_sha=s AND l.locator_sha IS NULL),
 (SELECT count(*) FROM p34_attachment_review.source_ref r WHERE r.snapshot_sha=s AND r.state='EXACT_LOCATOR'),
 (SELECT count(*) FROM p34_attachment_review.source_ref r WHERE r.snapshot_sha=s AND r.state='UNRESOLVED'),
 (SELECT count(*) FROM p34_attachment_review.source_ref r WHERE r.snapshot_sha=s AND r.state='CONFLICT')
 FROM p34_attachment_review.admission a WHERE a.snapshot_sha=s AND p34_attachment_review.reader_context(s)
$$;
-- Explicit owner conversation selection; not a global enumeration or raw asset identifier/path lookup.
CREATE FUNCTION p34_attachment_review.reader_conversation_page(s p34_attachment_review.digest,c p34_attachment_review.digest,after_sha p34_attachment_review.digest DEFAULT NULL,page_size integer DEFAULT 30)
 RETURNS TABLE(ref_sha p34_attachment_review.digest,link_state text,prefix_kind text,bytes bigint)
 LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
 SELECT r.ref_sha,r.state,l.prefix_kind,b.byte_size FROM p34_attachment_review.source_ref r
 LEFT JOIN p34_attachment_review.locator l USING(snapshot_sha,locator_sha)
 LEFT JOIN p34_attachment_review.blob b USING(snapshot_sha,blob_sha)
 WHERE p34_attachment_review.reader_context(s) AND r.snapshot_sha=s AND r.conversation_sha=c AND (after_sha IS NULL OR r.ref_sha>after_sha)
 AND page_size BETWEEN 1 AND 100 ORDER BY r.ref_sha LIMIT CASE WHEN page_size BETWEEN 1 AND 100 THEN page_size ELSE 0 END
$$;
REVOKE ALL ON FUNCTION p34_attachment_review.reader_context(p34_attachment_review.digest),
 p34_attachment_review.reader_summary(p34_attachment_review.digest),
 p34_attachment_review.reader_conversation_page(p34_attachment_review.digest,p34_attachment_review.digest,p34_attachment_review.digest,integer) FROM PUBLIC;
-- No project projection grant. Existing exact canonical approved source-node and separate attachment review are required.
