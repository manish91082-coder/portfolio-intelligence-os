-- Review-only read functions. Existing overlay remains dormant. No role or grant creation.
-- Reviewed display-only projection. No raw restore note/checkpoint/URI is returned.
CREATE FUNCTION p34_registry_overlay_review.display_backup_status(x text) RETURNS text LANGUAGE sql IMMUTABLE STRICT SET search_path=pg_catalog AS $$
 SELECT CASE x
 WHEN 'FOLDER READY / CONTENT BACKUP PENDING' THEN 'FOLDER_READY_BACKUP_PENDING'
 WHEN 'VERIFIED SOURCES + ENGLISH CONTENT APPROVAL MEMO' THEN 'VERIFIED_SOURCE_MEMO'
 WHEN 'VERIFIED HISTORICAL ARTIFACTS / CURRENT SITE SOURCE PENDING DRIVE COPY' THEN 'VERIFIED_HISTORICAL_CURRENT_BACKUP_PENDING'
 WHEN 'VERIFIED REV4 DELIVERABLE BACKUP' THEN 'VERIFIED_DELIVERABLE_BACKUP'
 WHEN 'FOLDER READY / LEGACY SOURCE CANDIDATE UNVERIFIED' THEN 'LEGACY_SOURCE_CANDIDATE_UNVERIFIED'
 ELSE NULL END
$$;
CREATE FUNCTION p34_registry_overlay_review.display_restore_status(x text) RETURNS text LANGUAGE sql IMMUTABLE STRICT SET search_path=pg_catalog AS $$
 SELECT CASE
 WHEN x='Not tested' THEN 'NOT_TESTED'
 WHEN x ~ '^Exact Drive SHA; Library [0-9]{1,4}-page text/raster/link equivalence; [0-9]{1,6} checks$' THEN 'SOURCE_EQUIVALENCE_RECORDED'
 WHEN x='Historical ZIP CRC/member hashes pass; current site exact archive recovery not tested' THEN 'HISTORICAL_VERIFIED_CURRENT_PENDING'
 WHEN x='ZIP CRC and all source member hashes verified' THEN 'ARCHIVE_MEMBERS_VERIFIED'
 ELSE NULL END
$$;
CREATE FUNCTION p34_registry_overlay_review.display_date_valid(x text) RETURNS boolean LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog AS $$
BEGIN
 IF x !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' OR octet_length(x)<>10 THEN RETURN false;END IF;
 RETURN x::date BETWEEN DATE '2000-01-01' AND DATE '2100-12-31' AND to_char(x::date,'YYYY-MM-DD')=x;
EXCEPTION WHEN OTHERS THEN RETURN false;END$$;
CREATE FUNCTION p34_registry_overlay_review.display_identifiers_valid(id text,n text) RETURNS boolean LANGUAGE sql IMMUTABLE STRICT SET search_path=pg_catalog AS $$
 SELECT octet_length(id) BETWEEN 1 AND 32 AND octet_length(id)=char_length(id) AND id COLLATE "C" ~ '^[A-Z0-9][A-Z0-9-]{0,31}$'
 AND octet_length(n) BETWEEN 1 AND 200 AND octet_length(n)=char_length(n) AND n=btrim(n) AND n COLLATE "C" ~ '^[A-Za-z0-9][A-Za-z0-9 ()-]{0,199}$'
 AND id !~ '[A-Za-z0-9_-]{24,}' AND n !~ '[A-Za-z0-9_-]{24,}'
 AND id !~* '(^|[^a-z0-9])(password|secret|credentials?|bearer|tokens?|api[ -]?key)([^a-z0-9]|$)'
 AND n !~* '(^|[^a-z0-9])(password|secret|credentials?|bearer|tokens?|api[ -]?key)([^a-z0-9]|$)'
$$;

CREATE FUNCTION p34_registry_overlay_review.reader_context(v int,snapshot_pin text,index_pin text,rowset_pin text)
RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog SET timezone='UTC' AS $$
 SELECT current_database()='portfolio'
 AND current_setting('transaction_isolation')='read committed' AND current_setting('transaction_read_only')='on'
 AND (SELECT setting::bigint FROM pg_settings WHERE name='statement_timeout') BETWEEN 1 AND 15000
 AND (SELECT setting::bigint FROM pg_settings WHERE name='idle_in_transaction_session_timeout') BETWEEN 1 AND 15000
 AND (SELECT setting::bigint FROM pg_settings WHERE name='lock_timeout') BETWEEN 1 AND 3000
 AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_registry_overlay_review.snapshot'::regclass)
 AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
 AND (
  session_user=current_user OR (
   session_user='p34_dashboard_reader'
   AND EXISTS(SELECT 1 FROM pg_roles r WHERE r.rolname=session_user AND r.rolcanlogin AND NOT(r.rolsuper OR r.rolcreaterole OR r.rolcreatedb OR r.rolreplication OR r.rolbypassrls OR r.rolinherit)
    AND NOT EXISTS(SELECT 1 FROM pg_auth_members am WHERE am.member=r.oid))
   AND NOT has_schema_privilege(session_user,'p34_registry_overlay_review','CREATE')
   AND NOT EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='p34_registry_overlay_review' AND c.relkind IN ('r','p','v','m','f') AND (has_table_privilege(session_user,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') OR has_any_column_privilege(session_user,c.oid,'SELECT,INSERT,UPDATE,REFERENCES')))
   AND NOT EXISTS(SELECT 1 FROM pg_proc f JOIN pg_namespace n ON n.oid=f.pronamespace WHERE n.nspname='p34_registry_overlay_review'
    AND NOT ((f.proname='reader_summary' AND f.proargtypes='23 25 25 25'::oidvector) OR (f.proname='reader_page' AND f.proargtypes='23 25 25 25 25 23 23'::oidvector))
    AND has_schema_privilege(session_user,n.oid,'USAGE') AND has_function_privilege(session_user,f.oid,'EXECUTE'))
  ))
 AND v IS NOT NULL AND v=(SELECT max(version) FROM p34_registry_overlay_review.snapshot)
 AND snapshot_pin ~ '^[0-9a-f]{64}$' AND index_pin ~ '^[0-9a-f]{64}$' AND rowset_pin ~ '^[0-9a-f]{64}$'
 AND EXISTS(SELECT 1 FROM p34_registry_overlay_review.snapshot s WHERE s.version=v AND s.snapshot_sha=snapshot_pin AND s.index_manifest_sha=index_pin
  AND s.source_range='A1:L59' AND s.source_modified_at BETWEEN TIMESTAMPTZ '2000-01-01 00:00:00+00' AND TIMESTAMPTZ '2100-12-31 23:59:59+00' AND s.review_state='INDEX_ONLY_REVIEW' AND NOT s.active AND NOT s.allows_conversation_assignment AND s.source_acl_owner_only)
 AND p34_registry_overlay_review.metadata_parity(v)
 AND p34_registry_overlay_review.rowset_digest(v)=rowset_pin
 AND NOT EXISTS(SELECT 1 FROM p34_registry_overlay_review.workstream w WHERE w.version=v AND
  (w.review_state<>'INDEX_WORKSTREAM_CANDIDATE' OR w.active OR w.allows_conversation_assignment OR NOT w.folder_acl_owner_only
  OR p34_registry_overlay_review.display_identifiers_valid(w.workstream_id,w.workstream_name) IS DISTINCT FROM true
  OR w.source_row NOT BETWEEN 2 AND 59 OR octet_length(w.source_range)>64 OR w.source_range<>('''Project Index''!A'||w.source_row::text||':L'||w.source_row::text)
  OR w.index_artifact_rows NOT BETWEEN 0 AND 100000
  OR p34_registry_overlay_review.display_backup_status(w.index_backup_status) IS NULL OR p34_registry_overlay_review.display_restore_status(w.index_restore_status) IS NULL
  OR p34_registry_overlay_review.display_date_valid(w.index_last_checked) IS DISTINCT FROM true))
$$;
-- Fixed function identity strings avoid forward regprocedure dependencies during schema installation.
CREATE FUNCTION p34_registry_overlay_review.reader_summary(v int,snapshot_pin text,index_pin text,rowset_pin text)
RETURNS TABLE(version int,source_modified_at timestamptz,total_workstreams bigint,review_state text,active boolean,allows_conversation_assignment boolean,snapshot_sha text,rowset_sha text)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog SET timezone='UTC' AS $$
BEGIN
 IF p34_registry_overlay_review.reader_context(v,snapshot_pin,index_pin,rowset_pin) IS DISTINCT FROM true THEN RAISE EXCEPTION 'overlay read denied' USING ERRCODE='P0001';END IF;
 RETURN QUERY SELECT s.version,s.source_modified_at,(SELECT count(*) FROM p34_registry_overlay_review.workstream w WHERE w.version=v),s.review_state,s.active,s.allows_conversation_assignment,s.snapshot_sha::text,rowset_pin
 FROM p34_registry_overlay_review.snapshot s WHERE s.version=v;
EXCEPTION WHEN query_canceled THEN RAISE EXCEPTION 'overlay read denied' USING ERRCODE='P0001'; WHEN OTHERS THEN RAISE EXCEPTION 'overlay read denied' USING ERRCODE='P0001';END$$;
CREATE FUNCTION p34_registry_overlay_review.reader_page(v int,snapshot_pin text,index_pin text,rowset_pin text,cohort text,after_row int DEFAULT NULL,lim int DEFAULT 20)
RETURNS TABLE(workstream_id text,workstream_name text,index_backup_status text,index_artifact_rows int,index_restore_status text,index_last_checked text,source_row int,source_range text,source_row_sha text,review_state text,active boolean,allows_conversation_assignment boolean)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog SET timezone='UTC' AS $$
BEGIN
 IF p34_registry_overlay_review.reader_context(v,snapshot_pin,index_pin,rowset_pin) IS DISTINCT FROM true
 OR cohort IS DISTINCT FROM 'INDEX_WORKSTREAM_CANDIDATE' OR lim IS NULL OR lim NOT BETWEEN 1 AND 20
 OR (after_row IS NOT NULL AND NOT EXISTS(SELECT 1 FROM p34_registry_overlay_review.workstream w WHERE w.version=v AND w.source_row=after_row AND w.review_state=cohort))
 THEN RAISE EXCEPTION 'overlay read denied' USING ERRCODE='P0001';END IF;
 RETURN QUERY SELECT w.workstream_id,w.workstream_name,p34_registry_overlay_review.display_backup_status(w.index_backup_status),w.index_artifact_rows,p34_registry_overlay_review.display_restore_status(w.index_restore_status),w.index_last_checked,w.source_row,w.source_range,w.source_row_sha::text,w.review_state,w.active,w.allows_conversation_assignment
 FROM p34_registry_overlay_review.workstream w WHERE w.version=v AND w.review_state=cohort AND (after_row IS NULL OR w.source_row>after_row)
 ORDER BY w.source_row LIMIT lim;
EXCEPTION WHEN query_canceled THEN RAISE EXCEPTION 'overlay read denied' USING ERRCODE='P0001'; WHEN OTHERS THEN RAISE EXCEPTION 'overlay read denied' USING ERRCODE='P0001';END$$;
REVOKE ALL ON FUNCTION p34_registry_overlay_review.display_backup_status(text),p34_registry_overlay_review.display_restore_status(text),p34_registry_overlay_review.display_date_valid(text),p34_registry_overlay_review.display_identifiers_valid(text,text),p34_registry_overlay_review.reader_context(int,text,text,text),p34_registry_overlay_review.reader_summary(int,text,text,text),p34_registry_overlay_review.reader_page(int,text,text,text,text,int,int) FROM PUBLIC;
