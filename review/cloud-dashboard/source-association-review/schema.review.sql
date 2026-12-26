-- Source-only dormant association evidence review. Never a source membership map.
CREATE SCHEMA p34_source_association_review;
REVOKE ALL ON SCHEMA p34_source_association_review FROM PUBLIC;
CREATE DOMAIN p34_source_association_review.sha AS text CHECK(VALUE ~ '^[0-9a-f]{64}$');
CREATE TABLE p34_source_association_review.manifest(
 version int PRIMARY KEY CHECK(version>0),source_manifest_sha p34_source_association_review.sha NOT NULL UNIQUE,
 source_project_id text NOT NULL,source_archive_sha p34_source_association_review.sha NOT NULL,
 original_registry_sha p34_source_association_review.sha NOT NULL,approval_sha p34_source_association_review.sha NOT NULL,approved_refs_sha p34_source_association_review.sha NOT NULL,approved_nodes_sha p34_source_association_review.sha NOT NULL,mapping_manifest_sha p34_source_association_review.sha NOT NULL,
 original_registry_count int NOT NULL CHECK(original_registry_count>0),approved_conversations int NOT NULL CHECK(approved_conversations>=0),approved_refs int NOT NULL CHECK(approved_refs>=0),
 overlay_version int NOT NULL CHECK(overlay_version>0),overlay_snapshot_sha p34_source_association_review.sha NOT NULL,overlay_index_manifest_sha p34_source_association_review.sha NOT NULL,overlay_rowset_sha p34_source_association_review.sha NOT NULL,
 flat_capture_sha p34_source_association_review.sha NOT NULL,flat_manifest_sha p34_source_association_review.sha NOT NULL,flat_rowset_sha p34_source_association_review.sha NOT NULL,
 page_capture_sha p34_source_association_review.sha NOT NULL,page_manifest_sha p34_source_association_review.sha NOT NULL,page_rowset_sha p34_source_association_review.sha NOT NULL,
 expected_candidates int NOT NULL CHECK(expected_candidates BETWEEN 1 AND 100),
 review_state text NOT NULL CHECK(review_state='SOURCE_ASSOCIATION_REVIEW_ONLY'),authority text NOT NULL CHECK(authority='NONE'),active boolean NOT NULL CHECK(NOT active),allows_assignment boolean NOT NULL CHECK(NOT allows_assignment),
 CHECK(flat_capture_sha<>page_capture_sha));
CREATE TABLE p34_source_association_review.candidate(
 version int REFERENCES p34_source_association_review.manifest,candidate_id p34_source_association_review.sha PRIMARY KEY,candidate_record_sha p34_source_association_review.sha NOT NULL UNIQUE,
 target_kind text NOT NULL CHECK(target_kind IN ('ORIGINAL_CANONICAL_REGISTRY','DORMANT_INDEX_WORKSTREAM')),
 target_id text NOT NULL CHECK(target_id ~ '^[A-Z0-9][A-Z0-9-]{0,31}$'),target_registry_row_sha p34_source_association_review.sha,target_overlay_row int,target_overlay_row_sha p34_source_association_review.sha,
 source_mode text NOT NULL CHECK(source_mode IN ('FLAT_VISIBLE','RAW_PAGE')),capture_sha p34_source_association_review.sha NOT NULL,manifest_sha p34_source_association_review.sha NOT NULL,
 conversation_id uuid NOT NULL,message_id uuid NOT NULL,body_sha p34_source_association_review.sha NOT NULL,byte_size int NOT NULL CHECK(byte_size BETWEEN 1 AND 1048576),
 created_at timestamptz NOT NULL,updated_at timestamptz,
 source_ordinal int,source_file_sha p34_source_association_review.sha,
 page_no int,fragment_ordinal int,start_offset int,end_offset int,page_sha p34_source_association_review.sha,chunk_sha p34_source_association_review.sha,
 author_role text NOT NULL CHECK(author_role='user'),content_state text NOT NULL CHECK(content_state='COMPLETE_VISIBLE'),
 evidence_rule text NOT NULL CHECK(evidence_rule IN ('MPPCB_AI_AUDIT_INSTITUTIONAL_DIRECTIVE','P34_PORTFOLIO_KNOWLEDGE_MIGRATION_DIRECTIVE')),
 direct_naming_scope text NOT NULL CHECK(direct_naming_scope='CURRENT_OWNER_NAMED_CAPTURE_REVIEW_ONLY'),
 historical_scope text NOT NULL CHECK(historical_scope='EXACT_COMPLETE_USER_ROLE_PATTERN_REVIEW_ONLY'),
 review_state text NOT NULL CHECK(review_state='CANDIDATE'),authority text NOT NULL CHECK(authority='NONE'),active boolean NOT NULL CHECK(NOT active),allows_assignment boolean NOT NULL CHECK(NOT allows_assignment),
 UNIQUE(version,conversation_id),UNIQUE(version,capture_sha,conversation_id,message_id),
 CHECK(candidate_id=encode(sha256(convert_to(concat_ws('|',target_kind,target_id,capture_sha::text,conversation_id::text,message_id::text,body_sha::text,evidence_rule),'UTF8')),'hex')),
 CHECK((target_kind='ORIGINAL_CANONICAL_REGISTRY' AND target_registry_row_sha IS NOT NULL AND target_overlay_row IS NULL AND target_overlay_row_sha IS NULL)
 OR (target_kind='DORMANT_INDEX_WORKSTREAM' AND target_registry_row_sha IS NULL AND target_overlay_row IS NOT NULL AND target_overlay_row>=2 AND target_overlay_row_sha IS NOT NULL)),
 CHECK((source_mode='FLAT_VISIBLE' AND source_ordinal IS NOT NULL AND source_ordinal>=0 AND source_file_sha IS NOT NULL AND updated_at IS NULL AND page_no IS NULL AND fragment_ordinal IS NULL AND start_offset IS NULL AND end_offset IS NULL AND page_sha IS NULL AND chunk_sha IS NULL)
 OR (source_mode='RAW_PAGE' AND source_ordinal IS NULL AND source_file_sha IS NULL AND updated_at IS NOT NULL AND page_no IS NOT NULL AND page_no>0 AND fragment_ordinal IS NOT NULL AND fragment_ordinal>=0 AND start_offset IS NOT NULL AND start_offset=0 AND end_offset IS NOT NULL AND end_offset>start_offset AND page_sha IS NOT NULL AND chunk_sha IS NOT NULL)));
CREATE FUNCTION p34_source_association_review.owner_only() RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT current_user=session_user AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_source_association_review.manifest'::regclass) AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
$$;
CREATE FUNCTION p34_source_association_review.base_record_matches(s p34_source_association_review.manifest) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT EXISTS(SELECT 1 FROM p34.runtime_identity i WHERE i.singleton AND i.project_id=s.source_project_id AND i.source_sha256=s.source_archive_sha AND (SELECT count(*) FROM p34.project_registry)=s.original_registry_count
 AND (SELECT count(DISTINCT conversation_id) FROM p34_project_evidence.approved_nodes)=s.approved_conversations AND (SELECT count(*) FROM p34_project_evidence.source_refs)=s.approved_refs
 AND (SELECT mapping_manifest_sha256 FROM p34_project_evidence.manifest WHERE singleton)=s.mapping_manifest_sha
 AND (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(r) ORDER BY project_id)::text,'UTF8')),'hex') FROM p34.project_registry r)=s.original_registry_sha
 AND (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(a) ORDER BY project_id,conversation_id)::text,'UTF8')),'hex') FROM p34_project_evidence.approvals a)=s.approval_sha
 AND (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(f) ORDER BY project_id,conversation_id,node_id,occurrence_sha256)::text,'UTF8')),'hex') FROM p34_project_evidence.source_refs f)=s.approved_refs_sha
 AND (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(n) ORDER BY project_id,conversation_id,node_id)::text,'UTF8')),'hex') FROM p34_project_evidence.approved_nodes n)=s.approved_nodes_sha
 AND EXISTS(SELECT 1 FROM p34_registry_overlay_review.snapshot o WHERE o.version=s.overlay_version AND o.snapshot_sha=s.overlay_snapshot_sha AND o.index_manifest_sha=s.overlay_index_manifest_sha AND NOT o.active AND NOT o.allows_conversation_assignment)
 AND p34_registry_overlay_review.metadata_parity(s.overlay_version) AND p34_registry_overlay_review.rowset_digest(s.overlay_version)=s.overlay_rowset_sha
 AND EXISTS(SELECT 1 FROM p34_capture_v3.capture f WHERE f.capture_sha=s.flat_capture_sha AND f.manifest_sha=s.flat_manifest_sha AND f.baseline_sha=s.source_archive_sha AND f.source_mode='FLAT_VISIBLE')
 AND p34_capture_v3.metadata_parity(s.flat_capture_sha) AND p34_capture_v3.rowset_digest(s.flat_capture_sha)=s.flat_rowset_sha
 AND EXISTS(SELECT 1 FROM p34_capture_v2.capture p WHERE p.capture_sha=s.page_capture_sha AND p.manifest_sha=s.page_manifest_sha AND p.baseline_sha=s.source_archive_sha)
 AND p34_capture_v2.rowset_digest(s.page_capture_sha)=s.page_rowset_sha
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.transport_control)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.complete_body) AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.complete_body)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.body_receipt) AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.body_receipt)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.owner_admission) AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.owner_admission)
 )
$$;
CREATE FUNCTION p34_source_association_review.base_matches(v int) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$SELECT EXISTS(SELECT 1 FROM p34_source_association_review.manifest s WHERE s.version=v AND p34_source_association_review.base_record_matches(s))$$;
CREATE FUNCTION p34_source_association_review.evidence_matches(c p34_source_association_review.candidate) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog SET timezone='UTC' AS $$
 SELECT EXISTS(SELECT 1 FROM p34_source_association_review.manifest s WHERE s.version=c.version AND p34_source_association_review.base_matches(s.version)
 AND NOT EXISTS(SELECT 1 FROM p34.conversations o WHERE o.conversation_id=c.conversation_id::text)
 AND NOT EXISTS(SELECT 1 FROM p34.messages o WHERE o.node_id=c.message_id::text)
 AND NOT EXISTS(SELECT 1 FROM p34_project_evidence.approvals a WHERE a.conversation_id=c.conversation_id::text)
 AND NOT EXISTS(SELECT 1 FROM p34_project_evidence.source_refs a WHERE a.conversation_id=c.conversation_id::text)
 AND NOT EXISTS(SELECT 1 FROM p34_increment.capture o WHERE o.conversation_id=c.conversation_id::text)
 AND (CASE c.target_kind WHEN 'ORIGINAL_CANONICAL_REGISTRY' THEN EXISTS(SELECT 1 FROM p34.project_registry r WHERE r.project_id=c.target_id AND encode(sha256(convert_to((SELECT jsonb_agg(to_jsonb(q) ORDER BY project_id)::text FROM p34.project_registry q WHERE q.project_id=r.project_id),'UTF8')),'hex')=c.target_registry_row_sha)
 ELSE NOT EXISTS(SELECT 1 FROM p34.project_registry r WHERE r.project_id=c.target_id) AND EXISTS(SELECT 1 FROM p34_registry_overlay_review.workstream w WHERE w.version=s.overlay_version AND w.workstream_id=c.target_id AND w.source_row=c.target_overlay_row AND w.source_row_sha=c.target_overlay_row_sha AND NOT w.active AND NOT w.allows_conversation_assignment) END)
 AND (CASE c.source_mode WHEN 'FLAT_VISIBLE' THEN c.capture_sha=s.flat_capture_sha AND c.manifest_sha=s.flat_manifest_sha
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.message m WHERE m.conversation_id=c.conversation_id OR m.message_id=c.message_id)
 AND EXISTS(SELECT 1 FROM p34_capture_v3.message m JOIN p34_capture_v3.flat_observation f USING(capture_sha,conversation_id,message_id) JOIN p34_capture_v3.thread t USING(capture_sha,conversation_id)
 WHERE m.capture_sha=c.capture_sha AND m.conversation_id=c.conversation_id AND m.message_id=c.message_id AND m.role='user' AND m.content_state='COMPLETE_VISIBLE' AND m.created_at=c.created_at AND m.updated_at IS NULL AND f.source_ordinal=c.source_ordinal AND f.observed_sha=c.body_sha AND f.observed_bytes=c.byte_size AND t.source_file_sha=c.source_file_sha)
 AND EXISTS(SELECT 1 FROM p34_capture_v3.body_plan b WHERE b.capture_sha=c.capture_sha AND b.conversation_id=c.conversation_id AND b.message_id=c.message_id AND b.expected_sha=c.body_sha AND b.byte_size=c.byte_size)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.message m WHERE m.capture_sha<>c.capture_sha AND (m.conversation_id=c.conversation_id OR m.message_id=c.message_id))
 ELSE c.capture_sha=s.page_capture_sha AND c.manifest_sha=s.page_manifest_sha
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.message m WHERE m.conversation_id=c.conversation_id OR m.message_id=c.message_id)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.message m WHERE m.capture_sha<>c.capture_sha AND (m.conversation_id=c.conversation_id OR m.message_id=c.message_id))
 AND EXISTS(SELECT 1 FROM p34_capture_v2.body_plan b WHERE b.capture_sha=c.capture_sha AND b.conversation_id=c.conversation_id AND b.message_id=c.message_id AND b.expected_sha=c.body_sha AND b.byte_size=c.byte_size)
 AND EXISTS(SELECT 1 FROM p34_capture_v2.message m JOIN p34_capture_v2.fragment f USING(capture_sha,conversation_id,message_id) JOIN p34_capture_v2.page p USING(capture_sha,conversation_id,page_no)
 WHERE m.capture_sha=c.capture_sha AND m.conversation_id=c.conversation_id AND m.message_id=c.message_id AND m.role='user' AND m.content_state='COMPLETE_VISIBLE' AND m.fragment_count=1 AND NOT f.omitted AND m.created_at=c.created_at AND m.updated_at=c.updated_at
 AND f.page_no=c.page_no AND f.ordinal=c.fragment_ordinal AND f.start_offset=c.start_offset AND f.end_offset=c.end_offset AND f.fragment_sha=c.body_sha AND f.fragment_bytes=c.byte_size AND p.page_sha=c.page_sha AND p.chunk_sha=c.chunk_sha) END))
$$;
CREATE FUNCTION p34_source_association_review.immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$BEGIN RAISE EXCEPTION 'immutable candidate evidence';END$$;
CREATE TRIGGER immutable_manifest BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_source_association_review.manifest FOR EACH STATEMENT EXECUTE FUNCTION p34_source_association_review.immutable();
CREATE TRIGGER immutable_candidate BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_source_association_review.candidate FOR EACH STATEMENT EXECUTE FUNCTION p34_source_association_review.immutable();
CREATE FUNCTION p34_source_association_review.guard_manifest() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN IF NOT p34_source_association_review.owner_only() OR NOT p34_source_association_review.base_record_matches(NEW) THEN RAISE EXCEPTION 'manifest base denied';END IF;RETURN NEW;END$$;
CREATE TRIGGER manifest_guard BEFORE INSERT ON p34_source_association_review.manifest FOR EACH ROW EXECUTE FUNCTION p34_source_association_review.guard_manifest();
CREATE FUNCTION p34_source_association_review.guard_candidate() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE s p34_source_association_review.manifest%ROWTYPE;
BEGIN IF NOT p34_source_association_review.owner_only() THEN RAISE EXCEPTION 'denied';END IF;
 SELECT * INTO STRICT s FROM p34_source_association_review.manifest WHERE version=NEW.version FOR UPDATE;
 IF NOT p34_source_association_review.evidence_matches(NEW) OR ((SELECT count(*) FROM p34_source_association_review.candidate WHERE version=NEW.version)>=s.expected_candidates AND NOT EXISTS(SELECT 1 FROM p34_source_association_review.candidate c WHERE c.candidate_id=NEW.candidate_id)) THEN RAISE EXCEPTION 'candidate evidence denied';END IF;
 RETURN NEW;END$$;
CREATE TRIGGER candidate_guard BEFORE INSERT ON p34_source_association_review.candidate FOR EACH ROW EXECUTE FUNCTION p34_source_association_review.guard_candidate();
CREATE FUNCTION p34_source_association_review.stage_metadata(v int,t text,rows jsonb) RETURNS int LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE cols text;n int;got int;
BEGIN IF NOT p34_source_association_review.owner_only() THEN RAISE EXCEPTION 'denied';END IF;
 cols:=CASE t WHEN 'manifest' THEN 'version,source_manifest_sha,source_project_id,source_archive_sha,original_registry_sha,approval_sha,approved_refs_sha,approved_nodes_sha,mapping_manifest_sha,original_registry_count,approved_conversations,approved_refs,overlay_version,overlay_snapshot_sha,overlay_index_manifest_sha,overlay_rowset_sha,flat_capture_sha,flat_manifest_sha,flat_rowset_sha,page_capture_sha,page_manifest_sha,page_rowset_sha,expected_candidates,review_state,authority,active,allows_assignment'
 WHEN 'candidate' THEN 'version,candidate_id,candidate_record_sha,target_kind,target_id,target_registry_row_sha,target_overlay_row,target_overlay_row_sha,source_mode,capture_sha,manifest_sha,conversation_id,message_id,body_sha,byte_size,created_at,updated_at,source_ordinal,source_file_sha,page_no,fragment_ordinal,start_offset,end_offset,page_sha,chunk_sha,author_role,content_state,evidence_rule,direct_naming_scope,historical_scope,review_state,authority,active,allows_assignment' END;
 IF cols IS NULL OR rows IS NULL OR jsonb_typeof(rows)<>'array' OR octet_length(rows::text)>65536 THEN RAISE EXCEPTION 'denied';END IF;
 n:=jsonb_array_length(rows);IF n NOT BETWEEN 1 AND 20 OR (t='manifest' AND n<>1)
 OR EXISTS(SELECT 1 FROM jsonb_array_elements(rows)e WHERE jsonb_typeof(e)<>'object' OR e->>'version' IS DISTINCT FROM v::text OR NOT(e?&string_to_array(cols,',')) OR (SELECT count(*) FROM jsonb_object_keys(e))<>cardinality(string_to_array(cols,','))) OR (SELECT count(DISTINCT e) FROM jsonb_array_elements(rows)e)<>n THEN RAISE EXCEPTION 'shape denied';END IF;
 EXECUTE format('INSERT INTO p34_source_association_review.%I(%s) SELECT %s FROM jsonb_populate_recordset(NULL::p34_source_association_review.%I,$1) ON CONFLICT DO NOTHING',t,cols,cols,t) USING rows;
 EXECUTE format('SELECT count(*) FROM jsonb_populate_recordset(NULL::p34_source_association_review.%I,$1) x JOIN p34_source_association_review.%I y ON to_jsonb(x)=to_jsonb(y)',t,t) INTO got USING rows;
 IF got<>n OR NOT p34_source_association_review.base_matches(v) THEN RAISE EXCEPTION 'typed mismatch';END IF;RETURN got;
 EXCEPTION WHEN OTHERS THEN RAISE EXCEPTION 'association stage denied' USING ERRCODE='P0001';END$$;
CREATE FUNCTION p34_source_association_review.metadata_parity(v int) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT p34_source_association_review.base_matches(v) AND EXISTS(SELECT 1 FROM p34_source_association_review.manifest s WHERE s.version=v AND (SELECT count(*) FROM p34_source_association_review.candidate c WHERE c.version=v)=s.expected_candidates AND NOT EXISTS(SELECT 1 FROM p34_source_association_review.candidate c WHERE c.version=v AND NOT p34_source_association_review.evidence_matches(c)))
$$;
CREATE FUNCTION p34_source_association_review.rowset_digest(v int) RETURNS p34_source_association_review.sha LANGUAGE sql STABLE SET search_path=pg_catalog SET timezone='UTC' AS $$
 SELECT encode(sha256(convert_to(jsonb_build_object('manifest',(SELECT to_jsonb(m) FROM p34_source_association_review.manifest m WHERE version=v),'candidates',(SELECT coalesce(jsonb_agg(to_jsonb(c) ORDER BY candidate_id),'[]') FROM p34_source_association_review.candidate c WHERE version=v))::text,'UTF8')),'hex')::p34_source_association_review.sha
$$;
REVOKE ALL ON DOMAIN p34_source_association_review.sha FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA p34_source_association_review FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p34_source_association_review FROM PUBLIC;
