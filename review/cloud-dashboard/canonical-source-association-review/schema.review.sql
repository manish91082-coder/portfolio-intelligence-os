-- Source-only review design. Not a migration. No grants, host wiring, body copies or assignments.
CREATE SCHEMA p34_canonical_association_review;
REVOKE ALL ON SCHEMA p34_canonical_association_review FROM PUBLIC;
CREATE DOMAIN p34_canonical_association_review.sha AS text CHECK (VALUE ~ '^[0-9a-f]{64}$');
CREATE TABLE p34_canonical_association_review.manifest (
  version integer PRIMARY KEY CHECK(version>0),
  -- Private, independently verified receipt/manifest digests; hashes alone do not authenticate authorship.
  source_manifest_sha p34_canonical_association_review.sha NOT NULL UNIQUE,
  private_review_receipt_sha p34_canonical_association_review.sha NOT NULL UNIQUE,
  source_project_id text NOT NULL CHECK(length(source_project_id) BETWEEN 1 AND 100),
  source_archive_sha p34_canonical_association_review.sha NOT NULL,
  mapping_manifest_sha p34_canonical_association_review.sha NOT NULL,
  overlay_version integer NOT NULL CHECK(overlay_version>0),
  overlay_snapshot_sha p34_canonical_association_review.sha NOT NULL,
  overlay_index_manifest_sha p34_canonical_association_review.sha NOT NULL,
  overlay_rowset_sha p34_canonical_association_review.sha NOT NULL,
  expected_candidates integer NOT NULL CHECK(expected_candidates BETWEEN 1 AND 100),
  expected_candidate_ids p34_canonical_association_review.sha[] NOT NULL,
  expected_candidate_set_sha p34_canonical_association_review.sha NOT NULL,
  review_state text NOT NULL CHECK(review_state='CANONICAL_SOURCE_ASSOCIATION_REVIEW_ONLY'),
  authority text NOT NULL CHECK(authority='NONE'),
  active boolean NOT NULL CHECK(NOT active),
  allows_assignment boolean NOT NULL CHECK(NOT allows_assignment),
  CHECK(cardinality(expected_candidate_ids)=expected_candidates)
);
CREATE TABLE p34_canonical_association_review.candidate(
  version integer NOT NULL REFERENCES p34_canonical_association_review.manifest,
  candidate_id p34_canonical_association_review.sha PRIMARY KEY,
  target_id text NOT NULL CHECK(target_id ~ '^[A-Z0-9][A-Z0-9-]{0,31}$' AND target_id !~ '^P([0-2][0-9]|3[0-4])$'),
  target_overlay_row integer NOT NULL CHECK(target_overlay_row>=2),
  target_overlay_row_sha p34_canonical_association_review.sha NOT NULL,
  conversation_id text NOT NULL CHECK(length(conversation_id) BETWEEN 1 AND 200 AND conversation_id !~ '[[:cntrl:]]'),
  node_id text NOT NULL CHECK(length(node_id) BETWEEN 1 AND 200 AND node_id !~ '[[:cntrl:]]'),
  author_role text NOT NULL CHECK(author_role IN ('user','assistant')),
  body_sha p34_canonical_association_review.sha NOT NULL,
  byte_size integer NOT NULL CHECK(byte_size BETWEEN 1 AND 1048576),
  source_locator_sha p34_canonical_association_review.sha NOT NULL,
  semantic_receipt_sha p34_canonical_association_review.sha NOT NULL,
  source_scope text NOT NULL CHECK(source_scope IN ('PRIMARY_USER_INTENT_CANDIDATE','PRIMARY_ASSISTANT_CONTEXT_ONLY','RELATED_USER_CONTEXT_ONLY','RELATED_ASSISTANT_CONTEXT_ONLY')),
  -- Source role is necessary, but it cannot establish topic meaning, current intent, novelty or authority.
  meaning_status text NOT NULL CHECK(meaning_status='CANDIDATE_ONLY_REQUIRES_SEPARATE_REVIEW'),
  review_state text NOT NULL CHECK(review_state='CANDIDATE'),
  authority text NOT NULL CHECK(authority='NONE'),
  active boolean NOT NULL CHECK(NOT active),
  allows_assignment boolean NOT NULL CHECK(NOT allows_assignment),
  UNIQUE(version,conversation_id,node_id),
  UNIQUE(version,semantic_receipt_sha),
  CHECK((author_role='user' AND source_scope IN ('PRIMARY_USER_INTENT_CANDIDATE','RELATED_USER_CONTEXT_ONLY'))
     OR (author_role='assistant' AND source_scope IN ('PRIMARY_ASSISTANT_CONTEXT_ONLY','RELATED_ASSISTANT_CONTEXT_ONLY'))),
  CHECK(candidate_id=encode(sha256(convert_to(jsonb_build_array(version,target_id,target_overlay_row,target_overlay_row_sha,conversation_id,node_id,author_role,body_sha,byte_size,source_locator_sha,semantic_receipt_sha,source_scope,meaning_status)::text,'UTF8')),'hex'))
);
CREATE FUNCTION p34_canonical_association_review.owner_only() RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT current_user=session_user
  AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_canonical_association_review.manifest'::regclass)
  AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_canonical_association_review.candidate'::regclass)
  AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
$$;
CREATE FUNCTION p34_canonical_association_review.base_record_matches(s p34_canonical_association_review.manifest) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT (SELECT count(*) FROM p34.runtime_identity)=1
 AND EXISTS(SELECT 1 FROM p34.runtime_identity i WHERE i.singleton AND i.project_id=s.source_project_id AND i.source_sha256=s.source_archive_sha)
 AND (SELECT count(*) FROM p34_project_evidence.manifest)=1
 AND EXISTS(SELECT 1 FROM p34_project_evidence.manifest a WHERE a.singleton AND a.source_project_id=s.source_project_id AND a.source_archive_sha256=s.source_archive_sha AND a.mapping_manifest_sha256=s.mapping_manifest_sha)
 AND EXISTS(SELECT 1 FROM p34_registry_overlay_review.snapshot o WHERE o.version=s.overlay_version AND o.snapshot_sha=s.overlay_snapshot_sha
  AND o.index_manifest_sha=s.overlay_index_manifest_sha AND o.source_project_id=s.source_project_id AND o.source_archive_sha=s.source_archive_sha
  AND o.mapping_manifest_sha=s.mapping_manifest_sha AND o.source_acl_owner_only AND o.review_state='INDEX_ONLY_REVIEW' AND NOT o.active AND NOT o.allows_conversation_assignment)
 AND p34_registry_overlay_review.metadata_parity(s.overlay_version) IS TRUE
 AND p34_registry_overlay_review.rowset_digest(s.overlay_version)::text=s.overlay_rowset_sha::text
 -- A later overlay makes these pins stale; require new review rather than substitution.
 AND NOT EXISTS(SELECT 1 FROM p34_registry_overlay_review.snapshot o WHERE o.version>s.overlay_version)
$$;
CREATE FUNCTION p34_canonical_association_review.evidence_matches(c p34_canonical_association_review.candidate) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT EXISTS(SELECT 1 FROM p34_canonical_association_review.manifest s WHERE s.version=c.version AND p34_canonical_association_review.base_record_matches(s)
 AND EXISTS(SELECT 1 FROM p34_registry_overlay_review.workstream w WHERE w.version=s.overlay_version AND w.workstream_id=c.target_id
  AND w.source_row=c.target_overlay_row AND w.source_row_sha::text=c.target_overlay_row_sha::text AND w.folder_acl_owner_only
  AND w.review_state='INDEX_WORKSTREAM_CANDIDATE' AND NOT w.active AND NOT w.allows_conversation_assignment)
 AND NOT EXISTS(SELECT 1 FROM p34.project_registry r WHERE r.project_id=c.target_id)
 AND (SELECT count(*) FROM p34.conversations o WHERE o.conversation_id=c.conversation_id)=1
 AND (SELECT count(*) FROM p34.messages n WHERE n.node_id=c.node_id)=1
 AND EXISTS(SELECT 1 FROM p34.messages n WHERE n.conversation_id=c.conversation_id AND n.node_id=c.node_id AND n.author_role=c.author_role
  AND n.body_sha256=c.body_sha::text AND octet_length(n.body_text)=c.byte_size
  AND CASE WHEN octet_length(n.body_text) BETWEEN 1 AND 1048576 THEN encode(sha256(convert_to(n.body_text,'UTF8')),'hex') ELSE NULL END=c.body_sha::text)
 -- Prior decision (including REJECTED/REVIEW_REQUIRED), source ref, or approved node bars this path.
 AND NOT EXISTS(SELECT 1 FROM p34_project_evidence.approvals a WHERE a.conversation_id=c.conversation_id)
 AND NOT EXISTS(SELECT 1 FROM p34_project_evidence.source_refs f WHERE f.conversation_id=c.conversation_id OR f.node_id=c.node_id)
 AND NOT EXISTS(SELECT 1 FROM p34_project_evidence.approved_nodes n WHERE n.conversation_id=c.conversation_id OR n.node_id=c.node_id)
 )
$$;
CREATE FUNCTION p34_canonical_association_review.immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'immutable canonical association review'; END$$;
CREATE TRIGGER immutable_manifest BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_canonical_association_review.manifest FOR EACH STATEMENT EXECUTE FUNCTION p34_canonical_association_review.immutable();
CREATE TRIGGER immutable_candidate BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_canonical_association_review.candidate FOR EACH STATEMENT EXECUTE FUNCTION p34_canonical_association_review.immutable();
CREATE FUNCTION p34_canonical_association_review.guard_manifest() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NOT p34_canonical_association_review.owner_only() OR p34_canonical_association_review.base_record_matches(NEW) IS DISTINCT FROM true
 OR (SELECT count(DISTINCT x) FROM unnest(NEW.expected_candidate_ids) x)<>NEW.expected_candidates
 OR NEW.expected_candidate_ids IS DISTINCT FROM (SELECT array_agg(x ORDER BY x) FROM unnest(NEW.expected_candidate_ids) x)
 OR encode(sha256(convert_to(to_jsonb(NEW.expected_candidate_ids)::text,'UTF8')),'hex') IS DISTINCT FROM NEW.expected_candidate_set_sha::text
 THEN RAISE EXCEPTION 'canonical association admission denied'; END IF;
 RETURN NEW;
END$$;
CREATE TRIGGER manifest_guard BEFORE INSERT ON p34_canonical_association_review.manifest FOR EACH ROW EXECUTE FUNCTION p34_canonical_association_review.guard_manifest();
CREATE FUNCTION p34_canonical_association_review.guard_candidate() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE s p34_canonical_association_review.manifest%ROWTYPE;
BEGIN
 IF NOT p34_canonical_association_review.owner_only() THEN RAISE EXCEPTION 'canonical association admission denied';END IF;
 SELECT * INTO STRICT s FROM p34_canonical_association_review.manifest WHERE version=NEW.version FOR UPDATE;
 IF p34_canonical_association_review.evidence_matches(NEW) IS DISTINCT FROM true
 OR NOT (NEW.candidate_id=ANY(s.expected_candidate_ids))
 OR (SELECT count(*) FROM p34_canonical_association_review.candidate c WHERE c.version=NEW.version)>=s.expected_candidates
 THEN RAISE EXCEPTION 'canonical association admission denied'; END IF;
 RETURN NEW;
END$$;
CREATE TRIGGER candidate_guard BEFORE INSERT ON p34_canonical_association_review.candidate FOR EACH ROW EXECUTE FUNCTION p34_canonical_association_review.guard_candidate();
CREATE FUNCTION p34_canonical_association_review.metadata_parity(v integer) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT p34_canonical_association_review.owner_only() AND EXISTS(SELECT 1 FROM p34_canonical_association_review.manifest s
 WHERE s.version=v AND p34_canonical_association_review.base_record_matches(s)
 AND (SELECT count(*) FROM p34_canonical_association_review.candidate c WHERE c.version=v)=s.expected_candidates
 AND (SELECT array_agg(c.candidate_id ORDER BY c.candidate_id) FROM p34_canonical_association_review.candidate c WHERE c.version=v)=s.expected_candidate_ids
 AND NOT EXISTS(SELECT 1 FROM p34_canonical_association_review.candidate c WHERE c.version=v AND p34_canonical_association_review.evidence_matches(c) IS DISTINCT FROM true))
$$;
-- Owner-only exact rowset receipt. It never returns locators, IDs or text, and incomplete/stale parity returns null.
CREATE FUNCTION p34_canonical_association_review.rowset_digest(v integer) RETURNS p34_canonical_association_review.sha LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT CASE WHEN p34_canonical_association_review.metadata_parity(v) THEN
 encode(sha256(convert_to(jsonb_build_object('manifest',(SELECT to_jsonb(s) FROM p34_canonical_association_review.manifest s WHERE s.version=v),'candidates',(SELECT jsonb_agg(to_jsonb(c) ORDER BY c.candidate_id) FROM p34_canonical_association_review.candidate c WHERE c.version=v))::text,'UTF8')),'hex')::p34_canonical_association_review.sha
 ELSE NULL END
$$;
-- No approved reader, stage transport, write service or API is provided; a future commissioning must be separate.
REVOKE ALL ON DOMAIN p34_canonical_association_review.sha FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA p34_canonical_association_review FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p34_canonical_association_review FROM PUBLIC;
