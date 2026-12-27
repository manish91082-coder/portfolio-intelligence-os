-- Generic dormant metadata-only schema. No fixture/private IDs, body table, reader or writer role/admission.
-- Apply only in independently verified isolated review branch with separately authorized exact plan.
CREATE SCHEMA p34_userarchive_review;
REVOKE ALL ON SCHEMA p34_userarchive_review FROM PUBLIC;
CREATE TABLE p34_userarchive_review.snapshot (
  capture_sha text NOT NULL CHECK (capture_sha ~ '^[0-9a-f]{64}$'),
  source_manifest_sha text NOT NULL CHECK (source_manifest_sha ~ '^[0-9a-f]{64}$'),
  source_inventory_manifest_sha text NOT NULL CHECK (source_inventory_manifest_sha ~ '^[0-9a-f]{64}$'),
  baseline_sha text NOT NULL CHECK (baseline_sha ~ '^[0-9a-f]{64}$'),
  source_thread_pages_sha text NOT NULL CHECK (source_thread_pages_sha ~ '^[0-9a-f]{64}$'),
  source_fragment_metadata_sha text NOT NULL CHECK (source_fragment_metadata_sha ~ '^[0-9a-f]{64}$'),
  source_attachment_metadata_sha text NOT NULL CHECK (source_attachment_metadata_sha ~ '^[0-9a-f]{64}$'),
  source_complete_body_stream_sha text NOT NULL CHECK (source_complete_body_stream_sha ~ '^[0-9a-f]{64}$'),
  source_duplicate_ref_sha text NOT NULL CHECK (source_duplicate_ref_sha ~ '^[0-9a-f]{64}$'),
  projection_payload_sha text NOT NULL CHECK (projection_payload_sha ~ '^[0-9a-f]{64}$'),
  partition_kind text NOT NULL CHECK (partition_kind ~ '^[A-Z_]+$'),
  review_state text NOT NULL CHECK (review_state ~ '^[A-Z_]+$'),
  authority text NOT NULL CHECK (authority ~ '^[A-Z_]+$'),
  active boolean NOT NULL,
  assignment boolean NOT NULL,
  body_transport boolean NOT NULL,
  expected_threads integer NOT NULL CHECK (expected_threads>=0),
  expected_pages integer NOT NULL CHECK (expected_pages>=0),
  expected_versions integer NOT NULL CHECK (expected_versions>=0),
  expected_fragments integer NOT NULL CHECK (expected_fragments>=0),
  expected_occurrences integer NOT NULL CHECK (expected_occurrences>=0),
  expected_attachments integer NOT NULL CHECK (expected_attachments>=0),
  expected_complete integer NOT NULL CHECK (expected_complete>=0),
  expected_omitted integer NOT NULL CHECK (expected_omitted>=0),
  expected_precutoff integer NOT NULL CHECK (expected_precutoff>=0),
  expected_partial integer NOT NULL CHECK (expected_partial>=0),
  expected_invalid integer NOT NULL CHECK (expected_invalid>=0),
  expected_duplicate integer NOT NULL CHECK (expected_duplicate>=0),
  expected_held_threads integer NOT NULL CHECK (expected_held_threads>=0),
  expected_bounded_threads integer NOT NULL CHECK (expected_bounded_threads>=0),
  expected_terminal_threads integer NOT NULL CHECK (expected_terminal_threads>=0),
  original_conversations integer NOT NULL CHECK (original_conversations>=0),
  original_messages integer NOT NULL CHECK (original_messages>=0),
  prior_v2_captures integer NOT NULL CHECK (prior_v2_captures>=0),
  prior_v2_threads integer NOT NULL CHECK (prior_v2_threads>=0),
  prior_v2_messages integer NOT NULL CHECK (prior_v2_messages>=0),
  prior_v2_bodies integer NOT NULL CHECK (prior_v2_bodies>=0),
  prior_v3_captures integer NOT NULL CHECK (prior_v3_captures>=0),
  prior_v3_threads integer NOT NULL CHECK (prior_v3_threads>=0),
  prior_v3_messages integer NOT NULL CHECK (prior_v3_messages>=0),
  prior_v3_bodies integer NOT NULL CHECK (prior_v3_bodies>=0),
  row_sha text NOT NULL CHECK (row_sha ~ '^[0-9a-f]{64}$'),
  PRIMARY KEY (capture_sha),
  CHECK (partition_kind='USER_ARCHIVE_WORKSPACE_UNRESOLVED' AND review_state='METADATA_REVIEW_ONLY' AND authority='NONE' AND NOT active AND NOT assignment AND NOT body_transport),
  CHECK (expected_versions=expected_complete+expected_omitted+expected_precutoff+expected_partial+expected_invalid+expected_duplicate),
  CHECK (expected_threads=expected_held_threads+expected_bounded_threads+expected_terminal_threads),
  CHECK (expected_threads BETWEEN 1 AND 500 AND expected_versions BETWEEN 0 AND 50000),
  CHECK (row_sha=encode(sha256(convert_to(coalesce(capture_sha::text,'-') || '|' || coalesce(source_manifest_sha::text,'-') || '|' || coalesce(source_inventory_manifest_sha::text,'-') || '|' || coalesce(baseline_sha::text,'-') || '|' || coalesce(source_thread_pages_sha::text,'-') || '|' || coalesce(source_fragment_metadata_sha::text,'-') || '|' || coalesce(source_attachment_metadata_sha::text,'-') || '|' || coalesce(source_complete_body_stream_sha::text,'-') || '|' || coalesce(source_duplicate_ref_sha::text,'-') || '|' || coalesce(projection_payload_sha::text,'-') || '|' || coalesce(partition_kind::text,'-') || '|' || coalesce(review_state::text,'-') || '|' || coalesce(authority::text,'-') || '|' || CASE WHEN active IS NULL THEN '-' WHEN active THEN '1' ELSE '0' END || '|' || CASE WHEN assignment IS NULL THEN '-' WHEN assignment THEN '1' ELSE '0' END || '|' || CASE WHEN body_transport IS NULL THEN '-' WHEN body_transport THEN '1' ELSE '0' END || '|' || coalesce(expected_threads::text,'-') || '|' || coalesce(expected_pages::text,'-') || '|' || coalesce(expected_versions::text,'-') || '|' || coalesce(expected_fragments::text,'-') || '|' || coalesce(expected_occurrences::text,'-') || '|' || coalesce(expected_attachments::text,'-') || '|' || coalesce(expected_complete::text,'-') || '|' || coalesce(expected_omitted::text,'-') || '|' || coalesce(expected_precutoff::text,'-') || '|' || coalesce(expected_partial::text,'-') || '|' || coalesce(expected_invalid::text,'-') || '|' || coalesce(expected_duplicate::text,'-') || '|' || coalesce(expected_held_threads::text,'-') || '|' || coalesce(expected_bounded_threads::text,'-') || '|' || coalesce(expected_terminal_threads::text,'-') || '|' || coalesce(original_conversations::text,'-') || '|' || coalesce(original_messages::text,'-') || '|' || coalesce(prior_v2_captures::text,'-') || '|' || coalesce(prior_v2_threads::text,'-') || '|' || coalesce(prior_v2_messages::text,'-') || '|' || coalesce(prior_v2_bodies::text,'-') || '|' || coalesce(prior_v3_captures::text,'-') || '|' || coalesce(prior_v3_threads::text,'-') || '|' || coalesce(prior_v3_messages::text,'-') || '|' || coalesce(prior_v3_bodies::text,'-'),'UTF8')),'hex'))
);
CREATE TABLE p34_userarchive_review.source_thread (
  capture_sha text NOT NULL CHECK (capture_sha ~ '^[0-9a-f]{64}$'),
  thread_key text NOT NULL CHECK (thread_key ~ '^[0-9a-f]{64}$'),
  source_conversation_id_sha text NOT NULL CHECK (source_conversation_id_sha ~ '^[0-9a-f]{64}$'),
  source_project_id_sha text CHECK (source_project_id_sha ~ '^[0-9a-f]{64}$'),
  source_scope text NOT NULL CHECK (source_scope ~ '^[A-Z_]+$'),
  source_workspace text NOT NULL CHECK (source_workspace ~ '^[A-Z_]+$'),
  identity_authority text NOT NULL CHECK (identity_authority ~ '^[A-Z_]+$'),
  source_listing_created_epoch text NOT NULL CHECK (source_listing_created_epoch ~ '^[0-9]{1,12}(\.[0-9]{1,9})?$'),
  source_listing_updated_epoch text NOT NULL CHECK (source_listing_updated_epoch ~ '^[0-9]{1,12}(\.[0-9]{1,9})?$'),
  visibility_state text NOT NULL CHECK (visibility_state ~ '^[A-Z_]+$'),
  hold_reason text CHECK (hold_reason ~ '^[A-Z_]+$'),
  terminal_previous_cursor boolean NOT NULL,
  previous_cursor_remaining boolean NOT NULL,
  page_count integer NOT NULL CHECK (page_count>=0),
  version_count integer NOT NULL CHECK (version_count>=0),
  fragment_count integer NOT NULL CHECK (fragment_count>=0),
  occurrence_count integer NOT NULL CHECK (occurrence_count>=0),
  attachment_count integer NOT NULL CHECK (attachment_count>=0),
  complete_count integer NOT NULL CHECK (complete_count>=0),
  omitted_count integer NOT NULL CHECK (omitted_count>=0),
  precutoff_count integer NOT NULL CHECK (precutoff_count>=0),
  partial_count integer NOT NULL CHECK (partial_count>=0),
  invalid_count integer NOT NULL CHECK (invalid_count>=0),
  duplicate_count integer NOT NULL CHECK (duplicate_count>=0),
  original_creation_alias_hint boolean NOT NULL,
  source_thread_metadata_sha text NOT NULL CHECK (source_thread_metadata_sha ~ '^[0-9a-f]{64}$'),
  row_sha text NOT NULL CHECK (row_sha ~ '^[0-9a-f]{64}$'),
  PRIMARY KEY (capture_sha,thread_key),
  FOREIGN KEY (capture_sha) REFERENCES p34_userarchive_review.snapshot (capture_sha),
  UNIQUE (capture_sha,source_conversation_id_sha),
  CHECK (source_scope IN ('POST_ORIGINAL_CUTOFF_NOT_CAPTURED','OLDER_CREATED_TIMESTAMP_ALIAS_HINT_UPDATED_AFTER_CUTOFF') AND source_workspace='UNRESOLVED' AND identity_authority='NONE'),
  CHECK (original_creation_alias_hint=(source_scope='OLDER_CREATED_TIMESTAMP_ALIAS_HINT_UPDATED_AFTER_CUTOFF')),
  CHECK (version_count=complete_count+omitted_count+precutoff_count+partial_count+invalid_count+duplicate_count),
  CHECK ((visibility_state='HELD_UNAVAILABLE' AND hold_reason IS NOT NULL AND NOT terminal_previous_cursor AND NOT previous_cursor_remaining AND page_count=0 AND version_count=0 AND fragment_count=0 AND occurrence_count=0 AND attachment_count=0) OR (visibility_state='ACCESSIBLE_TERMINAL' AND hold_reason IS NULL AND terminal_previous_cursor AND NOT previous_cursor_remaining AND page_count>0) OR (visibility_state='ACCESSIBLE_BOUNDED_OLDER' AND source_scope='OLDER_CREATED_TIMESTAMP_ALIAS_HINT_UPDATED_AFTER_CUTOFF' AND hold_reason IS NULL AND NOT terminal_previous_cursor AND previous_cursor_remaining AND page_count>0)),
  CHECK (hold_reason IS NULL OR hold_reason IN ('UNAVAILABLE_OR_NOT_EXACT_ID','PAGINATION_ERROR_OR_DENIED','REPEATED_CURSOR')),
  CHECK (row_sha=encode(sha256(convert_to(coalesce(capture_sha::text,'-') || '|' || coalesce(thread_key::text,'-') || '|' || coalesce(source_conversation_id_sha::text,'-') || '|' || coalesce(source_project_id_sha::text,'-') || '|' || coalesce(source_scope::text,'-') || '|' || coalesce(source_workspace::text,'-') || '|' || coalesce(identity_authority::text,'-') || '|' || coalesce(source_listing_created_epoch::text,'-') || '|' || coalesce(source_listing_updated_epoch::text,'-') || '|' || coalesce(visibility_state::text,'-') || '|' || coalesce(hold_reason::text,'-') || '|' || CASE WHEN terminal_previous_cursor IS NULL THEN '-' WHEN terminal_previous_cursor THEN '1' ELSE '0' END || '|' || CASE WHEN previous_cursor_remaining IS NULL THEN '-' WHEN previous_cursor_remaining THEN '1' ELSE '0' END || '|' || coalesce(page_count::text,'-') || '|' || coalesce(version_count::text,'-') || '|' || coalesce(fragment_count::text,'-') || '|' || coalesce(occurrence_count::text,'-') || '|' || coalesce(attachment_count::text,'-') || '|' || coalesce(complete_count::text,'-') || '|' || coalesce(omitted_count::text,'-') || '|' || coalesce(precutoff_count::text,'-') || '|' || coalesce(partial_count::text,'-') || '|' || coalesce(invalid_count::text,'-') || '|' || coalesce(duplicate_count::text,'-') || '|' || CASE WHEN original_creation_alias_hint IS NULL THEN '-' WHEN original_creation_alias_hint THEN '1' ELSE '0' END || '|' || coalesce(source_thread_metadata_sha::text,'-'),'UTF8')),'hex'))
);
CREATE TABLE p34_userarchive_review.source_page (
  capture_sha text NOT NULL CHECK (capture_sha ~ '^[0-9a-f]{64}$'),
  thread_key text NOT NULL CHECK (thread_key ~ '^[0-9a-f]{64}$'),
  page_key text NOT NULL CHECK (page_key ~ '^[0-9a-f]{64}$'),
  page_no integer NOT NULL CHECK (page_no>=0),
  anchor_message_id_sha text CHECK (anchor_message_id_sha ~ '^[0-9a-f]{64}$'),
  previous_cursor_sha text CHECK (previous_cursor_sha ~ '^[0-9a-f]{64}$'),
  next_cursor_sha text CHECK (next_cursor_sha ~ '^[0-9a-f]{64}$'),
  truncated boolean NOT NULL,
  returned_occurrences integer NOT NULL CHECK (returned_occurrences>=0),
  source_page_metadata_sha text NOT NULL CHECK (source_page_metadata_sha ~ '^[0-9a-f]{64}$'),
  request_cursor_sha text CHECK (request_cursor_sha ~ '^[0-9a-f]{64}$'),
  request_cursor_provenance text NOT NULL CHECK (request_cursor_provenance ~ '^[A-Z_]+$'),
  row_sha text NOT NULL CHECK (row_sha ~ '^[0-9a-f]{64}$'),
  PRIMARY KEY (capture_sha,thread_key,page_key),
  FOREIGN KEY (capture_sha,thread_key) REFERENCES p34_userarchive_review.source_thread (capture_sha,thread_key),
  UNIQUE(capture_sha,thread_key,page_no),
  CHECK (page_no>=1 AND request_cursor_provenance='DERIVED_PREVIOUS_RESPONSE' AND ((page_no=1 AND request_cursor_sha IS NULL) OR (page_no>1 AND request_cursor_sha IS NOT NULL))),
  CHECK (row_sha=encode(sha256(convert_to(coalesce(capture_sha::text,'-') || '|' || coalesce(thread_key::text,'-') || '|' || coalesce(page_key::text,'-') || '|' || coalesce(page_no::text,'-') || '|' || coalesce(anchor_message_id_sha::text,'-') || '|' || coalesce(previous_cursor_sha::text,'-') || '|' || coalesce(next_cursor_sha::text,'-') || '|' || CASE WHEN truncated IS NULL THEN '-' WHEN truncated THEN '1' ELSE '0' END || '|' || coalesce(returned_occurrences::text,'-') || '|' || coalesce(source_page_metadata_sha::text,'-') || '|' || coalesce(request_cursor_sha::text,'-') || '|' || coalesce(request_cursor_provenance::text,'-'),'UTF8')),'hex'))
);
CREATE TABLE p34_userarchive_review.source_version (
  capture_sha text NOT NULL CHECK (capture_sha ~ '^[0-9a-f]{64}$'),
  thread_key text NOT NULL CHECK (thread_key ~ '^[0-9a-f]{64}$'),
  version_key text NOT NULL CHECK (version_key ~ '^[0-9a-f]{64}$'),
  source_message_id_sha text NOT NULL CHECK (source_message_id_sha ~ '^[0-9a-f]{64}$'),
  role text NOT NULL CHECK (role IN ('user','assistant')),
  created_at_text text NOT NULL CHECK (created_at_text ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z$'),
  updated_at_text text NOT NULL CHECK (updated_at_text ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z$'),
  content_state text NOT NULL CHECK (content_state ~ '^[A-Z_]+$'),
  fragment_count integer NOT NULL CHECK (fragment_count>=0),
  complete_body_sha text CHECK (complete_body_sha ~ '^[0-9a-f]{64}$'),
  complete_body_bytes integer CHECK (complete_body_bytes>=0),
  row_sha text NOT NULL CHECK (row_sha ~ '^[0-9a-f]{64}$'),
  PRIMARY KEY (capture_sha,thread_key,version_key),
  FOREIGN KEY (capture_sha,thread_key) REFERENCES p34_userarchive_review.source_thread (capture_sha,thread_key),
  UNIQUE(capture_sha,thread_key,source_message_id_sha,role,created_at_text,updated_at_text),
  CHECK (role IN ('user','assistant') AND content_state IN ('COMPLETE_VISIBLE','PROVIDER_OMITTED','PRE_ORIGINAL_CUTOFF_METADATA_ONLY','PARTIAL_OR_CONFLICTING_VISIBLE_FRAGMENTS','INVALID_BODY_LENGTH','EXACT_ORIGINAL_BODY_REFERENCE_NO_RAW_DUPLICATE') AND fragment_count>=1),
  CHECK ((content_state='COMPLETE_VISIBLE' AND complete_body_sha IS NOT NULL AND complete_body_bytes IS NOT NULL AND complete_body_bytes BETWEEN 1 AND 1048576) OR (content_state<>'COMPLETE_VISIBLE' AND complete_body_sha IS NULL AND complete_body_bytes IS NULL)),
  CHECK (row_sha=encode(sha256(convert_to(coalesce(capture_sha::text,'-') || '|' || coalesce(thread_key::text,'-') || '|' || coalesce(version_key::text,'-') || '|' || coalesce(source_message_id_sha::text,'-') || '|' || coalesce(role::text,'-') || '|' || coalesce(created_at_text::text,'-') || '|' || coalesce(updated_at_text::text,'-') || '|' || coalesce(content_state::text,'-') || '|' || coalesce(fragment_count::text,'-') || '|' || coalesce(complete_body_sha::text,'-') || '|' || coalesce(complete_body_bytes::text,'-'),'UTF8')),'hex'))
);
CREATE TABLE p34_userarchive_review.source_fragment (
  capture_sha text NOT NULL CHECK (capture_sha ~ '^[0-9a-f]{64}$'),
  thread_key text NOT NULL CHECK (thread_key ~ '^[0-9a-f]{64}$'),
  version_key text NOT NULL CHECK (version_key ~ '^[0-9a-f]{64}$'),
  fragment_key text NOT NULL CHECK (fragment_key ~ '^[0-9a-f]{64}$'),
  start_offset integer NOT NULL CHECK (start_offset>=0),
  end_offset integer NOT NULL CHECK (end_offset>=0),
  provider_omitted boolean NOT NULL,
  representation_sha text NOT NULL CHECK (representation_sha ~ '^[0-9a-f]{64}$'),
  representation_bytes integer NOT NULL CHECK (representation_bytes>=0),
  occurrence_count integer NOT NULL CHECK (occurrence_count>=0),
  source_fragment_metadata_sha text NOT NULL CHECK (source_fragment_metadata_sha ~ '^[0-9a-f]{64}$'),
  row_sha text NOT NULL CHECK (row_sha ~ '^[0-9a-f]{64}$'),
  PRIMARY KEY (capture_sha,thread_key,version_key,fragment_key),
  FOREIGN KEY (capture_sha,thread_key,version_key) REFERENCES p34_userarchive_review.source_version (capture_sha,thread_key,version_key),
  CHECK (start_offset>=0 AND end_offset>=start_offset AND occurrence_count>=1),
  CHECK (row_sha=encode(sha256(convert_to(coalesce(capture_sha::text,'-') || '|' || coalesce(thread_key::text,'-') || '|' || coalesce(version_key::text,'-') || '|' || coalesce(fragment_key::text,'-') || '|' || coalesce(start_offset::text,'-') || '|' || coalesce(end_offset::text,'-') || '|' || CASE WHEN provider_omitted IS NULL THEN '-' WHEN provider_omitted THEN '1' ELSE '0' END || '|' || coalesce(representation_sha::text,'-') || '|' || coalesce(representation_bytes::text,'-') || '|' || coalesce(occurrence_count::text,'-') || '|' || coalesce(source_fragment_metadata_sha::text,'-'),'UTF8')),'hex'))
);
CREATE TABLE p34_userarchive_review.fragment_occurrence (
  capture_sha text NOT NULL CHECK (capture_sha ~ '^[0-9a-f]{64}$'),
  thread_key text NOT NULL CHECK (thread_key ~ '^[0-9a-f]{64}$'),
  page_key text NOT NULL CHECK (page_key ~ '^[0-9a-f]{64}$'),
  occurrence_key text NOT NULL CHECK (occurrence_key ~ '^[0-9a-f]{64}$'),
  ordinal integer NOT NULL CHECK (ordinal>=0),
  version_key text NOT NULL CHECK (version_key ~ '^[0-9a-f]{64}$'),
  fragment_key text NOT NULL CHECK (fragment_key ~ '^[0-9a-f]{64}$'),
  row_sha text NOT NULL CHECK (row_sha ~ '^[0-9a-f]{64}$'),
  PRIMARY KEY (capture_sha,thread_key,page_key,occurrence_key),
  FOREIGN KEY (capture_sha,thread_key,page_key) REFERENCES p34_userarchive_review.source_page (capture_sha,thread_key,page_key),
  FOREIGN KEY (capture_sha,thread_key,version_key,fragment_key) REFERENCES p34_userarchive_review.source_fragment (capture_sha,thread_key,version_key,fragment_key),
  UNIQUE(capture_sha,thread_key,page_key,ordinal),
  CHECK (row_sha=encode(sha256(convert_to(coalesce(capture_sha::text,'-') || '|' || coalesce(thread_key::text,'-') || '|' || coalesce(page_key::text,'-') || '|' || coalesce(occurrence_key::text,'-') || '|' || coalesce(ordinal::text,'-') || '|' || coalesce(version_key::text,'-') || '|' || coalesce(fragment_key::text,'-'),'UTF8')),'hex'))
);
CREATE TABLE p34_userarchive_review.attachment_observation (
  capture_sha text NOT NULL CHECK (capture_sha ~ '^[0-9a-f]{64}$'),
  thread_key text NOT NULL CHECK (thread_key ~ '^[0-9a-f]{64}$'),
  page_key text NOT NULL CHECK (page_key ~ '^[0-9a-f]{64}$'),
  occurrence_key text NOT NULL CHECK (occurrence_key ~ '^[0-9a-f]{64}$'),
  attachment_key text NOT NULL CHECK (attachment_key ~ '^[0-9a-f]{64}$'),
  attachment_metadata_sha text NOT NULL CHECK (attachment_metadata_sha ~ '^[0-9a-f]{64}$'),
  library_file_id_sha text CHECK (library_file_id_sha ~ '^[0-9a-f]{64}$'),
  file_id_sha text CHECK (file_id_sha ~ '^[0-9a-f]{64}$'),
  byte_size bigint CHECK (byte_size>=0),
  body_recovered boolean NOT NULL,
  row_sha text NOT NULL CHECK (row_sha ~ '^[0-9a-f]{64}$'),
  PRIMARY KEY (capture_sha,thread_key,page_key,occurrence_key,attachment_key),
  FOREIGN KEY (capture_sha,thread_key,page_key,occurrence_key) REFERENCES p34_userarchive_review.fragment_occurrence (capture_sha,thread_key,page_key,occurrence_key),
  CHECK (NOT body_recovered),
  CHECK (row_sha=encode(sha256(convert_to(coalesce(capture_sha::text,'-') || '|' || coalesce(thread_key::text,'-') || '|' || coalesce(page_key::text,'-') || '|' || coalesce(occurrence_key::text,'-') || '|' || coalesce(attachment_key::text,'-') || '|' || coalesce(attachment_metadata_sha::text,'-') || '|' || coalesce(library_file_id_sha::text,'-') || '|' || coalesce(file_id_sha::text,'-') || '|' || coalesce(byte_size::text,'-') || '|' || CASE WHEN body_recovered IS NULL THEN '-' WHEN body_recovered THEN '1' ELSE '0' END,'UTF8')),'hex'))
);
CREATE TABLE p34_userarchive_review.original_duplicate_ref (
  capture_sha text NOT NULL CHECK (capture_sha ~ '^[0-9a-f]{64}$'),
  thread_key text NOT NULL CHECK (thread_key ~ '^[0-9a-f]{64}$'),
  version_key text NOT NULL CHECK (version_key ~ '^[0-9a-f]{64}$'),
  original_node_id_sha text NOT NULL CHECK (original_node_id_sha ~ '^[0-9a-f]{64}$'),
  role text NOT NULL CHECK (role IN ('user','assistant')),
  body_sha text NOT NULL CHECK (body_sha ~ '^[0-9a-f]{64}$'),
  body_bytes integer NOT NULL CHECK (body_bytes>=0),
  exact_node_role_hash_match boolean NOT NULL,
  raw_body_stored boolean NOT NULL,
  identity_authority text NOT NULL CHECK (identity_authority ~ '^[A-Z_]+$'),
  source_duplicate_metadata_sha text NOT NULL CHECK (source_duplicate_metadata_sha ~ '^[0-9a-f]{64}$'),
  row_sha text NOT NULL CHECK (row_sha ~ '^[0-9a-f]{64}$'),
  PRIMARY KEY (capture_sha,thread_key,version_key),
  FOREIGN KEY (capture_sha,thread_key,version_key) REFERENCES p34_userarchive_review.source_version (capture_sha,thread_key,version_key),
  CHECK (role IN ('user','assistant') AND body_bytes BETWEEN 1 AND 1048576 AND exact_node_role_hash_match AND NOT raw_body_stored AND identity_authority='NONE'),
  CHECK (row_sha=encode(sha256(convert_to(coalesce(capture_sha::text,'-') || '|' || coalesce(thread_key::text,'-') || '|' || coalesce(version_key::text,'-') || '|' || coalesce(original_node_id_sha::text,'-') || '|' || coalesce(role::text,'-') || '|' || coalesce(body_sha::text,'-') || '|' || coalesce(body_bytes::text,'-') || '|' || CASE WHEN exact_node_role_hash_match IS NULL THEN '-' WHEN exact_node_role_hash_match THEN '1' ELSE '0' END || '|' || CASE WHEN raw_body_stored IS NULL THEN '-' WHEN raw_body_stored THEN '1' ELSE '0' END || '|' || coalesce(identity_authority::text,'-') || '|' || coalesce(source_duplicate_metadata_sha::text,'-'),'UTF8')),'hex'))
);
CREATE FUNCTION p34_userarchive_review.reject_mutation() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $guard$ BEGIN RAISE EXCEPTION 'review metadata immutable' USING ERRCODE='55000'; END $guard$;
CREATE TRIGGER source_thread_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_userarchive_review.source_thread FOR EACH STATEMENT EXECUTE FUNCTION p34_userarchive_review.reject_mutation();
CREATE TRIGGER source_page_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_userarchive_review.source_page FOR EACH STATEMENT EXECUTE FUNCTION p34_userarchive_review.reject_mutation();
CREATE TRIGGER source_version_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_userarchive_review.source_version FOR EACH STATEMENT EXECUTE FUNCTION p34_userarchive_review.reject_mutation();
CREATE TRIGGER source_fragment_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_userarchive_review.source_fragment FOR EACH STATEMENT EXECUTE FUNCTION p34_userarchive_review.reject_mutation();
CREATE TRIGGER fragment_occurrence_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_userarchive_review.fragment_occurrence FOR EACH STATEMENT EXECUTE FUNCTION p34_userarchive_review.reject_mutation();
CREATE TRIGGER attachment_observation_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_userarchive_review.attachment_observation FOR EACH STATEMENT EXECUTE FUNCTION p34_userarchive_review.reject_mutation();
CREATE TRIGGER original_duplicate_ref_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_userarchive_review.original_duplicate_ref FOR EACH STATEMENT EXECUTE FUNCTION p34_userarchive_review.reject_mutation();
CREATE TRIGGER snapshot_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_userarchive_review.snapshot FOR EACH STATEMENT EXECUTE FUNCTION p34_userarchive_review.reject_mutation();
REVOKE ALL ON ALL TABLES IN SCHEMA p34_userarchive_review FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p34_userarchive_review FROM PUBLIC;
-- No body transport, no admission, no reader grants, no role defaults. Owner only.

-- Reject inherited explicit grants/default ACL residue on the new objects before the installer transaction can commit.
DO $acl$
BEGIN
 IF EXISTS(SELECT 1 FROM pg_namespace n CROSS JOIN LATERAL aclexplode(CASE WHEN cardinality(coalesce(n.nspacl,acldefault('n',n.nspowner)))>0 THEN coalesce(n.nspacl,acldefault('n',n.nspowner)) ELSE NULL::aclitem[] END) a WHERE n.nspname='p34_userarchive_review' AND a.grantee<>n.nspowner)
 OR EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace CROSS JOIN LATERAL aclexplode(CASE WHEN cardinality(coalesce(c.relacl,acldefault('r',c.relowner)))>0 THEN coalesce(c.relacl,acldefault('r',c.relowner)) ELSE NULL::aclitem[] END) a WHERE n.nspname='p34_userarchive_review' AND c.relkind='r' AND a.grantee<>c.relowner)
 OR EXISTS(SELECT 1 FROM pg_attribute c JOIN pg_class t ON t.oid=c.attrelid JOIN pg_namespace n ON n.oid=t.relnamespace CROSS JOIN LATERAL aclexplode(CASE WHEN cardinality(c.attacl)>0 THEN c.attacl ELSE NULL::aclitem[] END) a WHERE n.nspname='p34_userarchive_review' AND c.attnum>0 AND NOT c.attisdropped AND a.grantee<>t.relowner)
 OR EXISTS(SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace CROSS JOIN LATERAL aclexplode(CASE WHEN cardinality(coalesce(p.proacl,acldefault('f',p.proowner)))>0 THEN coalesce(p.proacl,acldefault('f',p.proowner)) ELSE NULL::aclitem[] END) a WHERE n.nspname='p34_userarchive_review' AND a.grantee<>p.proowner)
 THEN RAISE EXCEPTION 'review namespace ACL is not owner-only' USING ERRCODE='42501';
 END IF;
END
$acl$;
