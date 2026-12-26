-- Source-only, dormant private project-index overlay. Never a second canonical registry.
CREATE SCHEMA p34_registry_overlay_review;
REVOKE ALL ON SCHEMA p34_registry_overlay_review FROM PUBLIC;
CREATE DOMAIN p34_registry_overlay_review.sha AS text CHECK(VALUE ~ '^[0-9a-f]{64}$');
CREATE TABLE p34_registry_overlay_review.snapshot(
 version int PRIMARY KEY CHECK(version>0),snapshot_sha p34_registry_overlay_review.sha NOT NULL UNIQUE,
 index_manifest_sha p34_registry_overlay_review.sha NOT NULL UNIQUE,source_file_ref_sha p34_registry_overlay_review.sha NOT NULL,
 source_sheet_ref_sha p34_registry_overlay_review.sha NOT NULL,source_range text NOT NULL CHECK(length(source_range) BETWEEN 1 AND 100),
 source_modified_at timestamptz NOT NULL,source_project_id text NOT NULL,source_archive_sha p34_registry_overlay_review.sha NOT NULL,
 original_registry_sha p34_registry_overlay_review.sha NOT NULL,approval_sha p34_registry_overlay_review.sha NOT NULL,
 approved_refs_sha p34_registry_overlay_review.sha NOT NULL,approved_nodes_sha p34_registry_overlay_review.sha NOT NULL,mapping_manifest_sha p34_registry_overlay_review.sha NOT NULL,
 original_registry_count int NOT NULL CHECK(original_registry_count>0),approved_conversations int NOT NULL CHECK(approved_conversations>=0),approved_refs int NOT NULL CHECK(approved_refs>=0),
 expected_workstreams int NOT NULL CHECK(expected_workstreams BETWEEN 1 AND 1000),previous_snapshot_sha p34_registry_overlay_review.sha REFERENCES p34_registry_overlay_review.snapshot(snapshot_sha),
 source_acl_owner_only boolean NOT NULL CHECK(source_acl_owner_only),review_state text NOT NULL DEFAULT 'INDEX_ONLY_REVIEW' CHECK(review_state='INDEX_ONLY_REVIEW'),
 active boolean NOT NULL DEFAULT false CHECK(NOT active),allows_conversation_assignment boolean NOT NULL DEFAULT false CHECK(NOT allows_conversation_assignment),
 CHECK((version=1 AND previous_snapshot_sha IS NULL) OR (version>1 AND previous_snapshot_sha IS NOT NULL)));
CREATE TABLE p34_registry_overlay_review.workstream(
 version int REFERENCES p34_registry_overlay_review.snapshot,workstream_id text CHECK(length(workstream_id) BETWEEN 1 AND 100),workstream_name text NOT NULL CHECK(length(workstream_name) BETWEEN 1 AND 500),
 source_row int NOT NULL CHECK(source_row>1),source_row_sha p34_registry_overlay_review.sha NOT NULL,source_range text NOT NULL CHECK(length(source_range) BETWEEN 1 AND 100),
 index_backup_status text NOT NULL CHECK(length(index_backup_status) BETWEEN 1 AND 500),index_artifact_rows int NOT NULL CHECK(index_artifact_rows>=0),
 index_latest_checkpoint_sha p34_registry_overlay_review.sha NOT NULL,index_has_checkpoint boolean NOT NULL,index_restore_status text NOT NULL CHECK(length(index_restore_status)<=4000),
 index_last_checked text NOT NULL CHECK(length(index_last_checked) BETWEEN 1 AND 200),source_note_sha p34_registry_overlay_review.sha NOT NULL,
 folder_reference_sha p34_registry_overlay_review.sha NOT NULL,folder_acl_owner_only boolean NOT NULL CHECK(folder_acl_owner_only),acl_evidence_recorded_at timestamptz NOT NULL,
 review_state text NOT NULL DEFAULT 'INDEX_WORKSTREAM_CANDIDATE' CHECK(review_state='INDEX_WORKSTREAM_CANDIDATE'),
 active boolean NOT NULL DEFAULT false CHECK(NOT active),allows_conversation_assignment boolean NOT NULL DEFAULT false CHECK(NOT allows_conversation_assignment),
 PRIMARY KEY(version,workstream_id),UNIQUE(version,source_row),UNIQUE(version,source_row_sha),UNIQUE(version,folder_reference_sha));
CREATE FUNCTION p34_registry_overlay_review.owner_only() RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT current_user=session_user AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_registry_overlay_review.snapshot'::regclass)
 AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
$$;
CREATE FUNCTION p34_registry_overlay_review.base_matches(v int) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT EXISTS(SELECT 1 FROM p34_registry_overlay_review.snapshot s JOIN p34.runtime_identity i ON i.singleton AND i.project_id=s.source_project_id AND i.source_sha256=s.source_archive_sha
 WHERE s.version=v AND (SELECT count(*) FROM p34.project_registry)=s.original_registry_count
 AND (SELECT count(DISTINCT conversation_id) FROM p34_project_evidence.approved_nodes)=s.approved_conversations
 AND (SELECT count(*) FROM p34_project_evidence.source_refs)=s.approved_refs
 AND (SELECT mapping_manifest_sha256 FROM p34_project_evidence.manifest WHERE singleton)=s.mapping_manifest_sha
 AND (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(r) ORDER BY project_id)::text,'UTF8')),'hex') FROM p34.project_registry r)=s.original_registry_sha
 AND (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(a) ORDER BY project_id,conversation_id)::text,'UTF8')),'hex') FROM p34_project_evidence.approvals a)=s.approval_sha
 AND (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(f) ORDER BY project_id,conversation_id,node_id,occurrence_sha256)::text,'UTF8')),'hex') FROM p34_project_evidence.source_refs f)=s.approved_refs_sha
 AND (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(n) ORDER BY project_id,conversation_id,node_id)::text,'UTF8')),'hex') FROM p34_project_evidence.approved_nodes n)=s.approved_nodes_sha)
$$;
CREATE FUNCTION p34_registry_overlay_review.immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$BEGIN RAISE EXCEPTION 'immutable overlay evidence';END$$;
CREATE TRIGGER immutable_snapshot BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_registry_overlay_review.snapshot FOR EACH STATEMENT EXECUTE FUNCTION p34_registry_overlay_review.immutable();
CREATE TRIGGER immutable_workstream BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_registry_overlay_review.workstream FOR EACH STATEMENT EXECUTE FUNCTION p34_registry_overlay_review.immutable();
CREATE FUNCTION p34_registry_overlay_review.guard_snapshot() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NOT p34_registry_overlay_review.owner_only() OR NOT EXISTS(SELECT 1 FROM p34.runtime_identity i WHERE i.singleton AND i.project_id=NEW.source_project_id AND i.source_sha256=NEW.source_archive_sha)
 OR (SELECT count(*) FROM p34.project_registry)<>NEW.original_registry_count
 OR (SELECT count(DISTINCT conversation_id) FROM p34_project_evidence.approved_nodes)<>NEW.approved_conversations
 OR (SELECT count(*) FROM p34_project_evidence.source_refs)<>NEW.approved_refs
 OR (SELECT mapping_manifest_sha256 FROM p34_project_evidence.manifest WHERE singleton) IS DISTINCT FROM NEW.mapping_manifest_sha
 OR (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(r) ORDER BY project_id)::text,'UTF8')),'hex') FROM p34.project_registry r) IS DISTINCT FROM NEW.original_registry_sha
 OR (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(a) ORDER BY project_id,conversation_id)::text,'UTF8')),'hex') FROM p34_project_evidence.approvals a) IS DISTINCT FROM NEW.approval_sha
 OR (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(f) ORDER BY project_id,conversation_id,node_id,occurrence_sha256)::text,'UTF8')),'hex') FROM p34_project_evidence.source_refs f) IS DISTINCT FROM NEW.approved_refs_sha
 OR (SELECT encode(sha256(convert_to(jsonb_agg(to_jsonb(n) ORDER BY project_id,conversation_id,node_id)::text,'UTF8')),'hex') FROM p34_project_evidence.approved_nodes n) IS DISTINCT FROM NEW.approved_nodes_sha
 OR (NEW.version>1 AND NOT EXISTS(SELECT 1 FROM p34_registry_overlay_review.snapshot s WHERE s.version=NEW.version-1 AND s.snapshot_sha=NEW.previous_snapshot_sha))
 THEN RAISE EXCEPTION 'base or version mismatch';END IF; RETURN NEW;
END$$;
CREATE TRIGGER snapshot_guard BEFORE INSERT ON p34_registry_overlay_review.snapshot FOR EACH ROW EXECUTE FUNCTION p34_registry_overlay_review.guard_snapshot();
CREATE FUNCTION p34_registry_overlay_review.guard_workstream() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE s p34_registry_overlay_review.snapshot%ROWTYPE;
BEGIN
 IF NOT p34_registry_overlay_review.owner_only() THEN RAISE EXCEPTION 'denied';END IF;
 SELECT * INTO STRICT s FROM p34_registry_overlay_review.snapshot WHERE version=NEW.version FOR UPDATE;
 IF NOT p34_registry_overlay_review.base_matches(NEW.version) OR EXISTS(SELECT 1 FROM p34.project_registry r WHERE r.project_id=NEW.workstream_id)
 OR ((SELECT count(*) FROM p34_registry_overlay_review.workstream WHERE version=NEW.version)>=s.expected_workstreams AND NOT EXISTS(SELECT 1 FROM p34_registry_overlay_review.workstream w WHERE w.version=NEW.version AND w.workstream_id=NEW.workstream_id))
 THEN RAISE EXCEPTION 'scope or collision denied';END IF;
 RETURN NEW;
END$$;
CREATE TRIGGER workstream_guard BEFORE INSERT ON p34_registry_overlay_review.workstream FOR EACH ROW EXECUTE FUNCTION p34_registry_overlay_review.guard_workstream();
CREATE FUNCTION p34_registry_overlay_review.stage_metadata(v int,t text,rows jsonb) RETURNS int LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE cols text;n int;got int;
BEGIN
 IF NOT p34_registry_overlay_review.owner_only() THEN RAISE EXCEPTION 'denied';END IF;
 cols:=CASE t WHEN 'snapshot' THEN 'version,snapshot_sha,index_manifest_sha,source_file_ref_sha,source_sheet_ref_sha,source_range,source_modified_at,source_project_id,source_archive_sha,original_registry_sha,approval_sha,approved_refs_sha,approved_nodes_sha,mapping_manifest_sha,original_registry_count,approved_conversations,approved_refs,expected_workstreams,previous_snapshot_sha,source_acl_owner_only,review_state,active,allows_conversation_assignment'
 WHEN 'workstream' THEN 'version,workstream_id,workstream_name,source_row,source_row_sha,source_range,index_backup_status,index_artifact_rows,index_latest_checkpoint_sha,index_has_checkpoint,index_restore_status,index_last_checked,source_note_sha,folder_reference_sha,folder_acl_owner_only,acl_evidence_recorded_at,review_state,active,allows_conversation_assignment' END;
 IF cols IS NULL OR rows IS NULL OR jsonb_typeof(rows)<>'array' OR octet_length(rows::text)>131072 THEN RAISE EXCEPTION 'denied';END IF;
 n:=jsonb_array_length(rows);
 IF n NOT BETWEEN 1 AND 20 OR (t='snapshot' AND n<>1)
 OR EXISTS(SELECT 1 FROM jsonb_array_elements(rows)e WHERE jsonb_typeof(e)<>'object' OR e->>'version' IS DISTINCT FROM v::text OR NOT(e?&string_to_array(cols,',')) OR (SELECT count(*) FROM jsonb_object_keys(e))<>cardinality(string_to_array(cols,',')))
 OR (SELECT count(DISTINCT e) FROM jsonb_array_elements(rows)e)<>n THEN RAISE EXCEPTION 'shape denied';END IF;
 EXECUTE format('INSERT INTO p34_registry_overlay_review.%I(%s) SELECT %s FROM jsonb_populate_recordset(NULL::p34_registry_overlay_review.%I,$1) ON CONFLICT DO NOTHING',t,cols,cols,t) USING rows;
 EXECUTE format('SELECT count(*) FROM jsonb_populate_recordset(NULL::p34_registry_overlay_review.%I,$1) x JOIN p34_registry_overlay_review.%I y ON to_jsonb(x)=to_jsonb(y)',t,t) INTO got USING rows;
 IF got<>n OR NOT p34_registry_overlay_review.base_matches(v) THEN RAISE EXCEPTION 'typed mismatch';END IF;RETURN got;
EXCEPTION WHEN OTHERS THEN RAISE EXCEPTION 'overlay stage denied' USING ERRCODE='P0001';END$$;
CREATE FUNCTION p34_registry_overlay_review.metadata_parity(v int) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT p34_registry_overlay_review.base_matches(v) AND EXISTS(SELECT 1 FROM p34_registry_overlay_review.snapshot s WHERE s.version=v AND (SELECT count(*) FROM p34_registry_overlay_review.workstream w WHERE w.version=v)=s.expected_workstreams
 AND NOT EXISTS(SELECT 1 FROM p34_registry_overlay_review.workstream w JOIN p34.project_registry r ON r.project_id=w.workstream_id WHERE w.version=v))
$$;
CREATE FUNCTION p34_registry_overlay_review.rowset_digest(v int) RETURNS p34_registry_overlay_review.sha LANGUAGE sql STABLE SET search_path=pg_catalog SET timezone='UTC' AS $$
 SELECT encode(sha256(convert_to(jsonb_build_object('snapshot',(SELECT to_jsonb(s) FROM p34_registry_overlay_review.snapshot s WHERE version=v),
 'workstreams',(SELECT coalesce(jsonb_agg(to_jsonb(w) ORDER BY source_row),'[]') FROM p34_registry_overlay_review.workstream w WHERE version=v))::text,'UTF8')),'hex')::p34_registry_overlay_review.sha
$$;
REVOKE ALL ON DOMAIN p34_registry_overlay_review.sha FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA p34_registry_overlay_review FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p34_registry_overlay_review FROM PUBLIC;
