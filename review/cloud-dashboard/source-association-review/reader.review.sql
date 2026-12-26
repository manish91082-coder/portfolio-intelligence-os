-- Review-only candidate metadata read contract. No membership approval, source UUID, body, grant, or host admission.
CREATE FUNCTION p34_source_association_review.reader_context(v int,manifest_pin text,rowset_pin text)
RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog SET timezone='UTC' AS $$
 SELECT current_database()='portfolio' AND current_setting('transaction_isolation')='read committed' AND current_setting('transaction_read_only')='on'
 AND (SELECT setting::bigint FROM pg_settings WHERE name='statement_timeout') BETWEEN 1 AND 15000
 AND (SELECT setting::bigint FROM pg_settings WHERE name='idle_in_transaction_session_timeout') BETWEEN 1 AND 15000
 AND (SELECT setting::bigint FROM pg_settings WHERE name='lock_timeout') BETWEEN 1 AND 3000
 AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_source_association_review.manifest'::regclass)
 AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
 AND (session_user=current_user OR (
   session_user='p34_dashboard_reader'
   AND EXISTS(SELECT 1 FROM pg_roles r WHERE r.rolname=session_user AND r.rolcanlogin AND NOT(r.rolsuper OR r.rolcreaterole OR r.rolcreatedb OR r.rolreplication OR r.rolbypassrls OR r.rolinherit)
    AND NOT EXISTS(SELECT 1 FROM pg_auth_members am WHERE am.member=r.oid))
   AND NOT has_schema_privilege(session_user,'p34_source_association_review','CREATE')
   AND NOT EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='p34_source_association_review' AND c.relkind IN ('r','p','v','m','f')
    AND (has_table_privilege(session_user,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') OR has_any_column_privilege(session_user,c.oid,'SELECT,INSERT,UPDATE,REFERENCES')))
   AND NOT EXISTS(SELECT 1 FROM pg_proc f JOIN pg_namespace n ON n.oid=f.pronamespace WHERE n.nspname='p34_source_association_review'
    AND NOT ((f.proname='reader_summary' AND f.proargtypes='23 25 25'::oidvector) OR (f.proname='reader_page' AND f.proargtypes='23 25 25 25 25 23'::oidvector))
    AND has_schema_privilege(session_user,n.oid,'USAGE') AND has_function_privilege(session_user,f.oid,'EXECUTE'))
 ))
 AND v IS NOT NULL AND v=(SELECT max(version) FROM p34_source_association_review.manifest)
 AND manifest_pin ~ '^[0-9a-f]{64}$' AND rowset_pin ~ '^[0-9a-f]{64}$'
 AND EXISTS(SELECT 1 FROM p34_source_association_review.manifest m WHERE m.version=v AND m.source_manifest_sha=manifest_pin
   AND m.review_state='SOURCE_ASSOCIATION_REVIEW_ONLY' AND m.authority='NONE' AND NOT m.active AND NOT m.allows_assignment)
 AND p34_source_association_review.metadata_parity(v)
 AND p34_source_association_review.rowset_digest(v)=rowset_pin
 AND NOT EXISTS(SELECT 1 FROM p34_source_association_review.candidate c WHERE c.version=v AND (
  c.review_state<>'CANDIDATE' OR c.authority<>'NONE' OR c.active OR c.allows_assignment
  OR c.direct_naming_scope<>'CURRENT_OWNER_NAMED_CAPTURE_REVIEW_ONLY' OR c.historical_scope<>'EXACT_COMPLETE_USER_ROLE_PATTERN_REVIEW_ONLY'
  OR c.author_role<>'user' OR c.content_state<>'COMPLETE_VISIBLE'
  OR octet_length(c.target_id) NOT BETWEEN 1 AND 32 OR octet_length(c.target_id)<>char_length(c.target_id)
  OR c.target_id COLLATE "C" !~ '^[A-Z0-9][A-Z0-9-]{0,31}$' OR c.target_id !~* '^[A-Z0-9-]+$'
  OR c.target_id ~ '[A-Za-z0-9_-]{24,}' OR c.target_id ~* '(^|[^a-z0-9])(password|secret|credentials?|bearer|tokens?|api[ -]?key)([^a-z0-9]|$)'
  OR c.byte_size NOT BETWEEN 1 AND 1048576
  OR (
   (c.target_kind='DORMANT_INDEX_WORKSTREAM' AND c.source_mode='FLAT_VISIBLE' AND c.evidence_rule='MPPCB_AI_AUDIT_INSTITUTIONAL_DIRECTIVE'
    AND c.source_ordinal BETWEEN 0 AND 4999 AND c.source_file_sha IS NOT NULL AND c.page_no IS NULL AND c.fragment_ordinal IS NULL AND c.start_offset IS NULL AND c.end_offset IS NULL AND c.page_sha IS NULL AND c.chunk_sha IS NULL)
   OR (c.target_kind='ORIGINAL_CANONICAL_REGISTRY' AND c.source_mode='RAW_PAGE' AND c.evidence_rule='P34_PORTFOLIO_KNOWLEDGE_MIGRATION_DIRECTIVE'
    AND c.source_ordinal IS NULL AND c.source_file_sha IS NULL AND c.page_no BETWEEN 1 AND 5000 AND c.fragment_ordinal BETWEEN 0 AND 4999 AND c.start_offset=0 AND c.end_offset BETWEEN 1 AND 1048576 AND c.end_offset<=c.byte_size AND c.page_sha IS NOT NULL AND c.chunk_sha IS NOT NULL)
  ) IS DISTINCT FROM true
 ))
$$;
CREATE FUNCTION p34_source_association_review.reader_summary(v int,manifest_pin text,rowset_pin text)
RETURNS TABLE(version int,total_candidates bigint,review_state text,authority text,active boolean,allows_assignment boolean,source_manifest_sha text,rowset_sha text)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 IF p34_source_association_review.reader_context(v,manifest_pin,rowset_pin) IS DISTINCT FROM true THEN RAISE EXCEPTION 'association review read denied' USING ERRCODE='P0001';END IF;
 RETURN QUERY SELECT m.version,(SELECT count(*) FROM p34_source_association_review.candidate c WHERE c.version=v),m.review_state,m.authority,m.active,m.allows_assignment,m.source_manifest_sha::text,rowset_pin
 FROM p34_source_association_review.manifest m WHERE m.version=v;
EXCEPTION WHEN query_canceled THEN RAISE EXCEPTION 'association review read denied' USING ERRCODE='P0001'; WHEN OTHERS THEN RAISE EXCEPTION 'association review read denied' USING ERRCODE='P0001';END$$;
CREATE FUNCTION p34_source_association_review.reader_page(v int,manifest_pin text,rowset_pin text,cohort text,after_candidate text DEFAULT NULL,lim int DEFAULT 20)
RETURNS TABLE(candidate_id text,candidate_record_sha text,target_kind text,target_id text,source_mode text,capture_sha text,manifest_sha text,body_sha text,byte_size int,evidence_rule text,source_ordinal int,source_file_sha text,page_no int,fragment_ordinal int,start_offset int,end_offset int,page_sha text,chunk_sha text,direct_naming_scope text,historical_scope text,review_state text,authority text,active boolean,allows_assignment boolean)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 IF p34_source_association_review.reader_context(v,manifest_pin,rowset_pin) IS DISTINCT FROM true
 OR cohort IS DISTINCT FROM 'CANDIDATE' OR lim IS NULL OR lim NOT BETWEEN 1 AND 20
 OR (after_candidate IS NOT NULL AND (after_candidate !~ '^[0-9a-f]{64}$' OR NOT EXISTS(SELECT 1 FROM p34_source_association_review.candidate c WHERE c.version=v AND c.candidate_id=after_candidate AND c.review_state=cohort)))
 THEN RAISE EXCEPTION 'association review read denied' USING ERRCODE='P0001';END IF;
 RETURN QUERY SELECT c.candidate_id::text,c.candidate_record_sha::text,c.target_kind,c.target_id,c.source_mode,c.capture_sha::text,c.manifest_sha::text,c.body_sha::text,c.byte_size,CASE c.evidence_rule WHEN 'MPPCB_AI_AUDIT_INSTITUTIONAL_DIRECTIVE' THEN 'OVERLAY_FLAT_VISIBLE_DIRECTIVE' ELSE 'ORIGINAL_RAW_PAGE_DIRECTIVE' END,c.source_ordinal,c.source_file_sha::text,c.page_no,c.fragment_ordinal,c.start_offset,c.end_offset,c.page_sha::text,c.chunk_sha::text,c.direct_naming_scope,c.historical_scope,c.review_state,c.authority,c.active,c.allows_assignment
 FROM p34_source_association_review.candidate c WHERE c.version=v AND c.review_state=cohort AND (after_candidate IS NULL OR c.candidate_id::text COLLATE "C">after_candidate COLLATE "C")
 ORDER BY c.candidate_id::text COLLATE "C" LIMIT lim;
EXCEPTION WHEN query_canceled THEN RAISE EXCEPTION 'association review read denied' USING ERRCODE='P0001'; WHEN OTHERS THEN RAISE EXCEPTION 'association review read denied' USING ERRCODE='P0001';END$$;
REVOKE ALL ON FUNCTION p34_source_association_review.reader_context(int,text,text),p34_source_association_review.reader_summary(int,text,text),p34_source_association_review.reader_page(int,text,text,text,text,int) FROM PUBLIC;
