-- Review-only. Existing p34_increment_writer remains NOLOGIN/expired until separately approved. No role creation.
CREATE TABLE p34_capture_v2.transport_control(
 singleton boolean PRIMARY KEY CHECK(singleton),capture_sha p34_capture_v2.sha NOT NULL REFERENCES p34_capture_v2.capture,
 runtime_project text NOT NULL,baseline_sha p34_capture_v2.sha NOT NULL,
 baseline_messages bigint NOT NULL CHECK(baseline_messages>0),baseline_conversations bigint NOT NULL CHECK(baseline_conversations>0),
 expected_threads int NOT NULL CHECK(expected_threads>0),expected_pages int NOT NULL CHECK(expected_pages>0),
 expected_messages int NOT NULL CHECK(expected_messages>0),expected_fragments int NOT NULL CHECK(expected_fragments>0),
 expected_complete int NOT NULL CHECK(expected_complete>0),expected_omitted int NOT NULL CHECK(expected_omitted>=0),
 expected_attachments int NOT NULL CHECK(expected_attachments>=0),expected_batches int NOT NULL CHECK(expected_batches BETWEEN 1 AND 100),
 expires_at timestamptz NOT NULL,enabled bool NOT NULL DEFAULT false, CHECK(expected_messages=expected_complete+expected_omitted));
CREATE TABLE p34_capture_v2.body_plan(
 capture_sha p34_capture_v2.sha NOT NULL,conversation_id uuid NOT NULL,message_id uuid NOT NULL,
 batch_sha p34_capture_v2.sha NOT NULL,ordinal int NOT NULL CHECK(ordinal BETWEEN 0 AND 19),
 expected_sha p34_capture_v2.sha NOT NULL,byte_size int NOT NULL CHECK(byte_size BETWEEN 1 AND 1048576),
 PRIMARY KEY(batch_sha,ordinal), UNIQUE(capture_sha,conversation_id,message_id),
 FOREIGN KEY(capture_sha,conversation_id,message_id) REFERENCES p34_capture_v2.message);
CREATE TABLE p34_capture_v2.body_receipt(batch_sha p34_capture_v2.sha PRIMARY KEY,capture_sha p34_capture_v2.sha NOT NULL REFERENCES p34_capture_v2.capture,verified_rows int NOT NULL CHECK(verified_rows BETWEEN 1 AND 20),committed_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TABLE p34_capture_v2.owner_admission(capture_sha p34_capture_v2.sha PRIMARY KEY REFERENCES p34_capture_v2.capture,receipt_sha p34_capture_v2.sha NOT NULL,staged_rowset_sha p34_capture_v2.sha NOT NULL);
REVOKE ALL ON p34_capture_v2.transport_control,p34_capture_v2.body_plan,p34_capture_v2.body_receipt,p34_capture_v2.owner_admission FROM PUBLIC;
CREATE FUNCTION p34_capture_v2.metadata_parity() RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT EXISTS(SELECT 1 FROM p34_capture_v2.transport_control t JOIN p34_capture_v2.capture c USING(capture_sha)
 JOIN p34.runtime_identity i ON i.singleton AND i.project_id=t.runtime_project AND i.source_sha256=t.baseline_sha
 WHERE t.singleton AND c.baseline_sha=t.baseline_sha
 AND (SELECT count(*) FROM p34.messages)=t.baseline_messages
 AND (SELECT count(*) FROM p34.conversations)=t.baseline_conversations
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.thread x JOIN p34.conversations p ON p.conversation_id=x.conversation_id::text WHERE x.capture_sha=t.capture_sha)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.thread x JOIN p34_increment.capture p ON p.conversation_id=x.conversation_id::text WHERE x.capture_sha=t.capture_sha)
 AND (SELECT count(*) FROM p34_capture_v2.thread WHERE capture_sha=t.capture_sha)=t.expected_threads
 AND (SELECT count(*) FROM p34_capture_v2.page WHERE capture_sha=t.capture_sha)=t.expected_pages
 AND (SELECT count(*) FROM p34_capture_v2.message WHERE capture_sha=t.capture_sha)=t.expected_messages
 AND (SELECT count(*) FROM p34_capture_v2.fragment WHERE capture_sha=t.capture_sha)=t.expected_fragments
 AND (SELECT count(*) FROM p34_capture_v2.attachment_metadata WHERE capture_sha=t.capture_sha)=t.expected_attachments
 AND (SELECT count(*) FROM p34_capture_v2.message WHERE capture_sha=t.capture_sha AND content_state='COMPLETE_VISIBLE')=t.expected_complete
 AND (SELECT count(*) FROM p34_capture_v2.message WHERE capture_sha=t.capture_sha AND content_state='OMITTED')=t.expected_omitted
 AND (SELECT count(*) FROM p34_capture_v2.body_plan WHERE capture_sha=t.capture_sha)=t.expected_complete
 AND (SELECT count(DISTINCT batch_sha) FROM p34_capture_v2.body_plan WHERE capture_sha=t.capture_sha)=t.expected_batches
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.body_plan p JOIN p34_capture_v2.message m USING(capture_sha,conversation_id,message_id)
 WHERE p.capture_sha=t.capture_sha AND (m.content_state<>'COMPLETE_VISIBLE' OR m.fragment_count<>1 OR NOT EXISTS(SELECT 1 FROM p34_capture_v2.fragment f WHERE (f.capture_sha,f.conversation_id,f.message_id)=(p.capture_sha,p.conversation_id,p.message_id) AND NOT f.omitted AND f.start_offset=0 AND f.fragment_sha=p.expected_sha AND f.fragment_bytes=p.byte_size)))
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.body_plan WHERE capture_sha<>t.capture_sha)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.message m WHERE m.capture_sha=t.capture_sha AND (m.fragment_count<>(SELECT count(*) FROM p34_capture_v2.fragment f WHERE (f.capture_sha,f.conversation_id,f.message_id)=(m.capture_sha,m.conversation_id,m.message_id)) OR EXISTS(SELECT 1 FROM p34_capture_v2.fragment f WHERE (f.capture_sha,f.conversation_id,f.message_id)=(m.capture_sha,m.conversation_id,m.message_id) AND f.omitted<>(m.content_state='OMITTED'))))
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v2.page p WHERE p.capture_sha=t.capture_sha AND p.fragment_count<>(SELECT count(*) FROM p34_capture_v2.fragment f WHERE (f.capture_sha,f.conversation_id,f.page_no)=(p.capture_sha,p.conversation_id,p.page_no)))
 )
$$;
CREATE FUNCTION p34_capture_v2.ingest_complete_batch(batch text,payload jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE ctl p34_capture_v2.transport_control%ROWTYPE;n int;got int;
BEGIN
 IF session_user<>'p34_increment_writer' OR current_database()<>'portfolio'
 OR current_user<>(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
 OR current_user<>(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_capture_v2.capture'::regclass)
 OR current_setting('transaction_read_only')<>'off' OR current_setting('transaction_isolation')<>'read committed'
 OR NOT EXISTS(SELECT 1 FROM pg_roles r WHERE r.rolname=session_user AND r.rolcanlogin AND r.rolvaliduntil>clock_timestamp() AND r.rolvaliduntil<=clock_timestamp()+interval '2 hours' AND r.rolconnlimit=1 AND NOT(r.rolsuper OR r.rolcreaterole OR r.rolcreatedb OR r.rolreplication OR r.rolbypassrls OR r.rolinherit) AND NOT EXISTS(SELECT 1 FROM pg_auth_members a WHERE a.member=r.oid))
 OR NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='p34_migration_writer' AND NOT rolcanlogin)
 OR has_schema_privilege(session_user,'p34_capture_v2','CREATE')
 OR has_schema_privilege(session_user,'p34_increment','USAGE') -- v1 transport must be separately closed/revoked
 OR EXISTS(SELECT 1 FROM p34_increment.transport_admission WHERE enabled)
 OR EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname IN ('p34','p34_project_evidence','p34_increment','p34_capture_v2','p34_intelligence','p34_attachment_review') AND c.relkind IN ('r','p','v','m','f') AND has_table_privilege(session_user,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
 OR EXISTS(SELECT 1 FROM pg_proc f JOIN pg_namespace n ON n.oid=f.pronamespace WHERE n.nspname IN ('p34','p34_project_evidence','p34_increment','p34_capture_v2','p34_intelligence','p34_attachment_review') AND f.oid<>'p34_capture_v2.ingest_complete_batch(text,jsonb)'::regprocedure AND has_schema_privilege(session_user,n.oid,'USAGE') AND has_function_privilege(session_user,f.oid,'EXECUTE'))
 THEN RAISE EXCEPTION 'denied';END IF;
 SELECT * INTO STRICT ctl FROM p34_capture_v2.transport_control WHERE singleton FOR UPDATE;
 IF NOT ctl.enabled OR ctl.expires_at<=clock_timestamp() OR ctl.expires_at>clock_timestamp()+interval '2 hours'
 OR EXISTS(SELECT 1 FROM p34_capture_v2.owner_admission)
 OR has_schema_privilege('p34_dashboard_reader','p34_capture_v2','USAGE')
 OR NOT p34_capture_v2.metadata_parity()
 THEN RAISE EXCEPTION 'denied';END IF;
 IF batch IS NULL OR batch !~ '^[0-9a-f]{64}$' OR payload IS NULL OR jsonb_typeof(payload)<>'array' OR octet_length(payload::text)>2097152 THEN RAISE EXCEPTION 'denied';END IF;
 SELECT count(*) INTO n FROM p34_capture_v2.body_plan WHERE batch_sha=batch AND capture_sha=ctl.capture_sha;
 IF n NOT BETWEEN 1 AND 20 OR jsonb_array_length(payload)<>n
 OR EXISTS(SELECT 1 FROM jsonb_array_elements(payload) e WHERE jsonb_typeof(e)<>'object' OR NOT(e?'ordinal' AND e?'body_text') OR (SELECT count(*) FROM jsonb_object_keys(e))<>2 OR jsonb_typeof(e->'ordinal')<>'number' OR (e->>'ordinal') !~ '^[0-9]+$' OR jsonb_typeof(e->'body_text')<>'string')
 THEN RAISE EXCEPTION 'denied';END IF;
 SELECT count(*) INTO got FROM jsonb_to_recordset(payload) x(ordinal int,body_text text) JOIN p34_capture_v2.body_plan p USING(ordinal)
 WHERE p.batch_sha=batch AND p.capture_sha=ctl.capture_sha AND octet_length(x.body_text)=p.byte_size AND encode(sha256(convert_to(x.body_text,'UTF8')),'hex')=p.expected_sha;
 IF got<>n OR (SELECT count(DISTINCT ordinal) FROM jsonb_to_recordset(payload) x(ordinal int,body_text text))<>n THEN RAISE EXCEPTION 'denied';END IF;
 INSERT INTO p34_capture_v2.complete_body(capture_sha,conversation_id,message_id,body_text,body_sha,byte_size)
 SELECT p.capture_sha,p.conversation_id,p.message_id,x.body_text,p.expected_sha,p.byte_size FROM p34_capture_v2.body_plan p JOIN jsonb_to_recordset(payload) x(ordinal int,body_text text) USING(ordinal) WHERE p.batch_sha=batch AND p.capture_sha=ctl.capture_sha
 ON CONFLICT DO NOTHING;
 IF EXISTS(SELECT 1 FROM p34_capture_v2.body_plan p LEFT JOIN p34_capture_v2.complete_body b USING(capture_sha,conversation_id,message_id) WHERE p.batch_sha=batch AND (b.body_sha IS DISTINCT FROM p.expected_sha OR b.byte_size IS DISTINCT FROM p.byte_size))
 THEN RAISE EXCEPTION 'denied';END IF;
 INSERT INTO p34_capture_v2.body_receipt(batch_sha,capture_sha,verified_rows) VALUES(batch,ctl.capture_sha,n) ON CONFLICT DO NOTHING;
 IF NOT EXISTS(SELECT 1 FROM p34_capture_v2.body_receipt WHERE batch_sha=batch AND capture_sha=ctl.capture_sha AND verified_rows=n) THEN RAISE EXCEPTION 'denied';END IF;
 RETURN jsonb_build_object('batch_sha',batch,'verified_rows',n,'status','DORMANT_VERIFIED');
EXCEPTION WHEN OTHERS THEN RAISE EXCEPTION 'increment002 transport rejected' USING ERRCODE='P0001';
END $$;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p34_capture_v2 FROM PUBLIC;
-- Exact owner later grants only schema USAGE and this one EXECUTE while role is NOLOGIN. No live grant here.
CREATE FUNCTION p34_capture_v2.plan_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF TG_OP<>'INSERT' OR EXISTS(SELECT 1 FROM p34_capture_v2.transport_control WHERE enabled) OR EXISTS(SELECT 1 FROM p34_capture_v2.owner_admission)
 THEN RAISE EXCEPTION 'immutable plan';END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER immutable_plan BEFORE INSERT OR UPDATE OR DELETE ON p34_capture_v2.body_plan FOR EACH ROW EXECUTE FUNCTION p34_capture_v2.plan_guard();
CREATE TRIGGER no_truncate_plan BEFORE TRUNCATE ON p34_capture_v2.body_plan FOR EACH STATEMENT EXECUTE FUNCTION p34_capture_v2.reject_change();
CREATE TRIGGER immutable_receipt BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_capture_v2.body_receipt FOR EACH STATEMENT EXECUTE FUNCTION p34_capture_v2.reject_change();
CREATE FUNCTION p34_capture_v2.control_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF TG_OP='DELETE' OR EXISTS(SELECT 1 FROM p34_capture_v2.owner_admission) OR (TG_OP='UPDATE' AND to_jsonb(OLD)-'enabled'-'expires_at'<>to_jsonb(NEW)-'enabled'-'expires_at')
 THEN RAISE EXCEPTION 'immutable control identity'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER control_guard BEFORE INSERT OR UPDATE OR DELETE ON p34_capture_v2.transport_control FOR EACH ROW EXECUTE FUNCTION p34_capture_v2.control_guard();
CREATE TRIGGER no_truncate_control BEFORE TRUNCATE ON p34_capture_v2.transport_control FOR EACH STATEMENT EXECUTE FUNCTION p34_capture_v2.reject_change();
CREATE FUNCTION p34_capture_v2.rowset_digest(s p34_capture_v2.sha) RETURNS p34_capture_v2.sha LANGUAGE sql STABLE SET search_path=pg_catalog SET timezone='UTC' AS $$
 SELECT encode(sha256(convert_to(jsonb_build_object(
 'capture',(SELECT to_jsonb(t) FROM p34_capture_v2.capture t WHERE capture_sha=s),
 'threads',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id),'[]') FROM p34_capture_v2.thread t WHERE capture_sha=s),
 'pages',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id,page_no),'[]') FROM p34_capture_v2.page t WHERE capture_sha=s),
 'messages',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id,message_id),'[]') FROM p34_capture_v2.message t WHERE capture_sha=s),
 'fragments',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id,page_no,ordinal),'[]') FROM p34_capture_v2.fragment t WHERE capture_sha=s),
 'body_metadata',(SELECT coalesce(jsonb_agg(to_jsonb(t)-'body_text' ORDER BY conversation_id,message_id),'[]') FROM p34_capture_v2.complete_body t WHERE capture_sha=s),
 'attachments',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id,message_id,metadata_sha),'[]') FROM p34_capture_v2.attachment_metadata t WHERE capture_sha=s),
 'plans',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY batch_sha,ordinal),'[]') FROM p34_capture_v2.body_plan t WHERE capture_sha=s)
 )::text,'UTF8')),'hex')::p34_capture_v2.sha
$$;
CREATE FUNCTION p34_capture_v2.guard_owner_admission() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF TG_OP<>'INSERT' OR current_user<>session_user OR current_user<>(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)
 OR current_user<>(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_capture_v2.capture'::regclass)
 OR current_setting('transaction_isolation')<>'serializable'
 OR NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='p34_increment_writer' AND NOT rolcanlogin)
 OR has_schema_privilege('p34_increment_writer','p34_capture_v2','USAGE')
 OR has_schema_privilege('p34_dashboard_reader','p34_capture_v2','USAGE')
 OR NOT p34_capture_v2.metadata_parity()
 OR NOT EXISTS(SELECT 1 FROM p34_capture_v2.transport_control t WHERE singleton AND capture_sha=NEW.capture_sha AND NOT enabled
 AND (SELECT count(*) FROM p34_capture_v2.complete_body WHERE capture_sha=t.capture_sha)=t.expected_complete
 AND (SELECT count(*) FROM p34_capture_v2.body_receipt WHERE capture_sha=t.capture_sha)=t.expected_batches
 AND (SELECT sum(verified_rows) FROM p34_capture_v2.body_receipt WHERE capture_sha=t.capture_sha)=t.expected_complete)
 OR EXISTS(SELECT 1 FROM p34_capture_v2.body_plan p LEFT JOIN p34_capture_v2.complete_body b USING(capture_sha,conversation_id,message_id) WHERE p.capture_sha=NEW.capture_sha AND (b.body_sha IS DISTINCT FROM p.expected_sha OR b.byte_size IS DISTINCT FROM p.byte_size))
 OR EXISTS(SELECT 1 FROM p34_capture_v2.body_receipt r WHERE r.capture_sha=NEW.capture_sha AND r.verified_rows<>(SELECT count(*) FROM p34_capture_v2.body_plan p WHERE p.capture_sha=r.capture_sha AND p.batch_sha=r.batch_sha))
 OR NEW.staged_rowset_sha<>p34_capture_v2.rowset_digest(NEW.capture_sha)
 THEN RAISE EXCEPTION 'owner admission rejected';END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER owner_admission_guard BEFORE INSERT OR UPDATE OR DELETE ON p34_capture_v2.owner_admission FOR EACH ROW EXECUTE FUNCTION p34_capture_v2.guard_owner_admission();
CREATE TRIGGER no_truncate_admission BEFORE TRUNCATE ON p34_capture_v2.owner_admission FOR EACH STATEMENT EXECUTE FUNCTION p34_capture_v2.reject_change();
CREATE FUNCTION p34_capture_v2.seal_insert_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN IF EXISTS(SELECT 1 FROM p34_capture_v2.owner_admission a WHERE a.capture_sha=NEW.capture_sha) THEN RAISE EXCEPTION 'sealed capture'; END IF; RETURN NEW; END$$;
DO $$DECLARE t text;BEGIN FOREACH t IN ARRAY ARRAY['capture','thread','page','message','fragment','complete_body','attachment_metadata','body_receipt'] LOOP EXECUTE format('CREATE TRIGGER sealed_insert BEFORE INSERT ON p34_capture_v2.%I FOR EACH ROW EXECUTE FUNCTION p34_capture_v2.seal_insert_guard()',t); END LOOP;END$$;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p34_capture_v2 FROM PUBLIC;
