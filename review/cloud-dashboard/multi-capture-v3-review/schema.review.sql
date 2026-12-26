-- Source-only REVIEW candidate. No runtime grants, role creation, control, search, or changes to v1/v2.
CREATE SCHEMA p34_capture_v3;
REVOKE ALL ON SCHEMA p34_capture_v3 FROM PUBLIC;
CREATE DOMAIN p34_capture_v3.sha AS text CHECK(VALUE ~ '^[0-9a-f]{64}$');
CREATE TABLE p34_capture_v3.capture(
 capture_sha p34_capture_v3.sha PRIMARY KEY,baseline_sha p34_capture_v3.sha NOT NULL,manifest_sha p34_capture_v3.sha NOT NULL,
 source_project text NOT NULL,source_mode text NOT NULL CHECK(source_mode IN ('FLAT_VISIBLE','RAW_PAGE')),
 expected_threads int NOT NULL CHECK(expected_threads BETWEEN 1 AND 100),
 expected_messages int NOT NULL CHECK(expected_messages BETWEEN 1 AND 5000),
 expected_complete int NOT NULL CHECK(expected_complete>=0),expected_omitted int NOT NULL CHECK(expected_omitted>=0),
 expected_pages int NOT NULL CHECK(expected_pages>=0),expected_fragments int NOT NULL CHECK(expected_fragments>=0),
 expected_attachments int NOT NULL CHECK(expected_attachments>=0),expected_batches int NOT NULL CHECK(expected_batches>=0),
 CHECK(expected_messages=expected_complete+expected_omitted),
 CHECK((source_mode='FLAT_VISIBLE' AND expected_pages=0 AND expected_fragments=0) OR (source_mode='RAW_PAGE' AND expected_pages>0 AND expected_fragments>=expected_messages)),
 CHECK((expected_complete=0)=(expected_batches=0)));
CREATE TABLE p34_capture_v3.thread(capture_sha p34_capture_v3.sha REFERENCES p34_capture_v3.capture,conversation_id uuid UNIQUE,source_file_sha p34_capture_v3.sha NOT NULL,PRIMARY KEY(capture_sha,conversation_id));
CREATE TABLE p34_capture_v3.message(capture_sha p34_capture_v3.sha,conversation_id uuid,message_id uuid,
 role text NOT NULL CHECK(role IN ('user','assistant')),created_at timestamptz NOT NULL,updated_at timestamptz,
 content_state text NOT NULL CHECK(content_state IN ('COMPLETE_VISIBLE','OMITTED')),
 observed_fragments int NOT NULL CHECK(observed_fragments>=1),
 PRIMARY KEY(capture_sha,conversation_id,message_id),UNIQUE(capture_sha,conversation_id,message_id,content_state),
 FOREIGN KEY(capture_sha,conversation_id) REFERENCES p34_capture_v3.thread);
-- Flattened connector history carries exact original ordinal, version hash, observed text digest/size and count, NO fabricated offsets/pages.
CREATE TABLE p34_capture_v3.flat_observation(capture_sha p34_capture_v3.sha,conversation_id uuid,message_id uuid,
 source_ordinal int NOT NULL CHECK(source_ordinal>=0),observed_version_sha p34_capture_v3.sha NOT NULL,observed_sha p34_capture_v3.sha NOT NULL,observed_bytes int NOT NULL CHECK(observed_bytes>=0),
 PRIMARY KEY(capture_sha,conversation_id,message_id),UNIQUE(capture_sha,conversation_id,source_ordinal),
 FOREIGN KEY(capture_sha,conversation_id,message_id) REFERENCES p34_capture_v3.message);
CREATE TABLE p34_capture_v3.page(capture_sha p34_capture_v3.sha,conversation_id uuid,page_no int CHECK(page_no>0),
 page_sha p34_capture_v3.sha NOT NULL,chunk_sha p34_capture_v3.sha NOT NULL,fragment_count int NOT NULL CHECK(fragment_count>0),
 PRIMARY KEY(capture_sha,conversation_id,page_no),FOREIGN KEY(capture_sha,conversation_id) REFERENCES p34_capture_v3.thread);
CREATE TABLE p34_capture_v3.fragment(capture_sha p34_capture_v3.sha,conversation_id uuid,message_id uuid,page_no int,
 ordinal int CHECK(ordinal>=0),start_offset int NOT NULL CHECK(start_offset>=0),end_offset int NOT NULL CHECK(end_offset>=start_offset),
 fragment_sha p34_capture_v3.sha NOT NULL,fragment_bytes int NOT NULL CHECK(fragment_bytes>=0),omitted boolean NOT NULL,
 PRIMARY KEY(capture_sha,conversation_id,page_no,ordinal),UNIQUE(capture_sha,conversation_id,message_id,start_offset,end_offset),
 FOREIGN KEY(capture_sha,conversation_id,page_no) REFERENCES p34_capture_v3.page,
 FOREIGN KEY(capture_sha,conversation_id,message_id) REFERENCES p34_capture_v3.message);
CREATE TABLE p34_capture_v3.attachment_metadata(capture_sha p34_capture_v3.sha,conversation_id uuid,message_id uuid,metadata_sha p34_capture_v3.sha,byte_size bigint CHECK(byte_size>=0),
 PRIMARY KEY(capture_sha,conversation_id,message_id,metadata_sha),FOREIGN KEY(capture_sha,conversation_id,message_id) REFERENCES p34_capture_v3.message);
CREATE TABLE p34_capture_v3.body_plan(capture_sha p34_capture_v3.sha,conversation_id uuid,message_id uuid,batch_sha p34_capture_v3.sha,ordinal int NOT NULL CHECK(ordinal BETWEEN 0 AND 19),
 expected_sha p34_capture_v3.sha NOT NULL,byte_size int NOT NULL CHECK(byte_size BETWEEN 1 AND 1048576),
 content_state text GENERATED ALWAYS AS ('COMPLETE_VISIBLE') STORED,
 PRIMARY KEY(capture_sha,batch_sha,ordinal),UNIQUE(capture_sha,conversation_id,message_id),
 FOREIGN KEY(capture_sha,conversation_id,message_id,content_state) REFERENCES p34_capture_v3.message(capture_sha,conversation_id,message_id,content_state));
CREATE TABLE p34_capture_v3.complete_body(capture_sha p34_capture_v3.sha,conversation_id uuid,message_id uuid,body_text text NOT NULL,body_sha p34_capture_v3.sha NOT NULL,byte_size int NOT NULL CHECK(byte_size BETWEEN 1 AND 1048576),
 PRIMARY KEY(capture_sha,conversation_id,message_id),FOREIGN KEY(capture_sha,conversation_id,message_id) REFERENCES p34_capture_v3.body_plan(capture_sha,conversation_id,message_id),
 CHECK(octet_length(body_text)=byte_size AND encode(sha256(convert_to(body_text,'UTF8')),'hex')=body_sha));
CREATE TABLE p34_capture_v3.body_receipt(capture_sha p34_capture_v3.sha REFERENCES p34_capture_v3.capture,batch_sha p34_capture_v3.sha,verified_rows int NOT NULL CHECK(verified_rows BETWEEN 1 AND 20),PRIMARY KEY(capture_sha,batch_sha));
CREATE TABLE p34_capture_v3.owner_admission(capture_sha p34_capture_v3.sha PRIMARY KEY REFERENCES p34_capture_v3.capture,review_receipt_sha p34_capture_v3.sha NOT NULL,rowset_sha p34_capture_v3.sha NOT NULL);
CREATE FUNCTION p34_capture_v3.immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$BEGIN RAISE EXCEPTION 'immutable';END$$;
CREATE FUNCTION p34_capture_v3.insert_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE mode text;
BEGIN SELECT source_mode INTO STRICT mode FROM p34_capture_v3.capture WHERE capture_sha=NEW.capture_sha FOR UPDATE;
 IF EXISTS(SELECT 1 FROM p34_capture_v3.owner_admission WHERE capture_sha=NEW.capture_sha) THEN RAISE EXCEPTION 'sealed';END IF;
 IF (TG_TABLE_NAME='flat_observation' AND mode<>'FLAT_VISIBLE') OR (TG_TABLE_NAME IN ('page','fragment') AND mode<>'RAW_PAGE') THEN RAISE EXCEPTION 'wrong provenance mode';END IF;
 RETURN NEW;
END$$;
DO $$DECLARE t text;BEGIN FOREACH t IN ARRAY ARRAY['capture','thread','message','flat_observation','page','fragment','attachment_metadata','body_plan','complete_body','body_receipt','owner_admission'] LOOP
 EXECUTE format('CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON p34_capture_v3.%I FOR EACH STATEMENT EXECUTE FUNCTION p34_capture_v3.immutable()',t);
 IF t NOT IN ('capture','owner_admission') THEN EXECUTE format('CREATE TRIGGER scoped BEFORE INSERT ON p34_capture_v3.%I FOR EACH ROW EXECUTE FUNCTION p34_capture_v3.insert_guard()',t);END IF;
 END LOOP;END$$;
CREATE FUNCTION p34_capture_v3.metadata_parity(s p34_capture_v3.sha) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT EXISTS(SELECT 1 FROM p34_capture_v3.capture c JOIN p34.runtime_identity i ON i.singleton AND i.project_id=c.source_project AND i.source_sha256=c.baseline_sha WHERE c.capture_sha=s
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.thread t JOIN p34.conversations p ON p.conversation_id=t.conversation_id::text WHERE t.capture_sha=s)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.thread t JOIN p34_increment.capture p ON p.conversation_id=t.conversation_id::text WHERE t.capture_sha=s)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.thread t JOIN p34_capture_v2.thread p ON p.conversation_id=t.conversation_id WHERE t.capture_sha=s)
 AND (SELECT count(*) FROM p34_capture_v3.thread WHERE capture_sha=s)=c.expected_threads
 AND (SELECT count(*) FROM p34_capture_v3.message WHERE capture_sha=s)=c.expected_messages
 AND (SELECT count(*) FROM p34_capture_v3.message WHERE capture_sha=s AND content_state='COMPLETE_VISIBLE')=c.expected_complete
 AND (SELECT count(*) FROM p34_capture_v3.message WHERE capture_sha=s AND content_state='OMITTED')=c.expected_omitted
 AND (SELECT count(*) FROM p34_capture_v3.flat_observation WHERE capture_sha=s)=CASE WHEN c.source_mode='FLAT_VISIBLE' THEN c.expected_messages ELSE 0 END
 AND (SELECT count(*) FROM p34_capture_v3.page WHERE capture_sha=s)=c.expected_pages
 AND (SELECT count(*) FROM p34_capture_v3.fragment WHERE capture_sha=s)=c.expected_fragments
 AND (SELECT count(*) FROM p34_capture_v3.attachment_metadata WHERE capture_sha=s)=c.expected_attachments
 AND (SELECT count(*) FROM p34_capture_v3.body_plan WHERE capture_sha=s)=c.expected_complete
 AND (SELECT count(DISTINCT batch_sha) FROM p34_capture_v3.body_plan WHERE capture_sha=s)=c.expected_batches
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.body_plan WHERE capture_sha=s GROUP BY batch_sha HAVING min(ordinal)<>0 OR max(ordinal)<>count(*)-1)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.page p WHERE p.capture_sha=s AND (p.fragment_count<>(SELECT count(*) FROM p34_capture_v3.fragment f WHERE (f.capture_sha,f.conversation_id,f.page_no)=(p.capture_sha,p.conversation_id,p.page_no)) OR EXISTS(SELECT 1 FROM p34_capture_v3.fragment f WHERE (f.capture_sha,f.conversation_id,f.page_no)=(p.capture_sha,p.conversation_id,p.page_no) GROUP BY f.capture_sha HAVING min(ordinal)<>0 OR max(ordinal)<>count(*)-1)))
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.message m WHERE m.capture_sha=s AND c.source_mode='RAW_PAGE' AND (m.observed_fragments<>(SELECT count(*) FROM p34_capture_v3.fragment f WHERE (f.capture_sha,f.conversation_id,f.message_id)=(m.capture_sha,m.conversation_id,m.message_id)) OR EXISTS(SELECT 1 FROM p34_capture_v3.fragment f WHERE (f.capture_sha,f.conversation_id,f.message_id)=(m.capture_sha,m.conversation_id,m.message_id) AND f.omitted<>(m.content_state='OMITTED'))))
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.fragment f JOIN p34_capture_v3.fragment g USING(capture_sha,conversation_id,message_id) WHERE f.capture_sha=s AND f.start_offset<g.start_offset AND f.end_offset>g.start_offset)
 AND NOT EXISTS(SELECT 1 FROM p34_capture_v3.body_plan p JOIN p34_capture_v3.message m USING(capture_sha,conversation_id,message_id)
 WHERE p.capture_sha=s AND (CASE WHEN c.source_mode='FLAT_VISIBLE' THEN NOT EXISTS(SELECT 1 FROM p34_capture_v3.flat_observation f WHERE (f.capture_sha,f.conversation_id,f.message_id)=(p.capture_sha,p.conversation_id,p.message_id) AND f.observed_sha=p.expected_sha AND f.observed_bytes=p.byte_size)
 ELSE m.observed_fragments<>1 OR NOT EXISTS(SELECT 1 FROM p34_capture_v3.fragment f WHERE (f.capture_sha,f.conversation_id,f.message_id)=(p.capture_sha,p.conversation_id,p.message_id) AND NOT f.omitted AND f.start_offset=0 AND f.fragment_sha=p.expected_sha AND f.fragment_bytes=p.byte_size) END))
 )
$$;
CREATE FUNCTION p34_capture_v3.owner_only() RETURNS bool LANGUAGE sql STABLE SET search_path=pg_catalog AS $$SELECT current_user=session_user AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34_capture_v3.capture'::regclass) AND current_user=(SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='p34.messages'::regclass)$$;
-- Caller-supplied body only; no identity or hash supplied. Owner-only REVIEW fixture, NOT a runtime transport function.
CREATE FUNCTION p34_capture_v3.ingest_complete(s p34_capture_v3.sha,b p34_capture_v3.sha,payload jsonb) RETURNS jsonb LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE n int;got int;BEGIN
 IF NOT p34_capture_v3.owner_only() THEN RAISE EXCEPTION 'denied';END IF;
 PERFORM 1 FROM p34_capture_v3.capture WHERE capture_sha=s FOR UPDATE;
 IF NOT FOUND OR EXISTS(SELECT 1 FROM p34_capture_v3.owner_admission WHERE capture_sha=s) OR NOT p34_capture_v3.metadata_parity(s) THEN RAISE EXCEPTION 'denied';END IF;
 IF payload IS NULL OR jsonb_typeof(payload)<>'array' OR octet_length(payload::text)>2097152 THEN RAISE EXCEPTION 'denied';END IF;
 SELECT count(*) INTO n FROM p34_capture_v3.body_plan WHERE capture_sha=s AND batch_sha=b;
 IF n NOT BETWEEN 1 AND 20 OR jsonb_array_length(payload)<>n OR EXISTS(SELECT 1 FROM jsonb_array_elements(payload) e WHERE jsonb_typeof(e)<>'object' OR NOT(e?'ordinal' AND e?'body_text') OR (SELECT count(*) FROM jsonb_object_keys(e))<>2 OR jsonb_typeof(e->'ordinal')<>'number' OR (e->>'ordinal') !~ '^[0-9]+$' OR jsonb_typeof(e->'body_text')<>'string') THEN RAISE EXCEPTION 'denied';END IF;
 SELECT count(*) INTO got FROM jsonb_to_recordset(payload) x(ordinal int,body_text text) JOIN p34_capture_v3.body_plan p USING(ordinal) WHERE p.capture_sha=s AND p.batch_sha=b AND octet_length(x.body_text)=p.byte_size AND encode(sha256(convert_to(x.body_text,'UTF8')),'hex')=p.expected_sha;
 IF got<>n OR (SELECT count(DISTINCT ordinal) FROM jsonb_to_recordset(payload) x(ordinal int,body_text text))<>n THEN RAISE EXCEPTION 'denied';END IF;
 INSERT INTO p34_capture_v3.complete_body(capture_sha,conversation_id,message_id,body_text,body_sha,byte_size)
 SELECT p.capture_sha,p.conversation_id,p.message_id,x.body_text,p.expected_sha,p.byte_size FROM p34_capture_v3.body_plan p JOIN jsonb_to_recordset(payload) x(ordinal int,body_text text) USING(ordinal) WHERE p.capture_sha=s AND p.batch_sha=b ON CONFLICT DO NOTHING;
 IF EXISTS(SELECT 1 FROM p34_capture_v3.body_plan p LEFT JOIN p34_capture_v3.complete_body x USING(capture_sha,conversation_id,message_id) WHERE p.capture_sha=s AND p.batch_sha=b AND (x.body_sha IS DISTINCT FROM p.expected_sha OR x.byte_size IS DISTINCT FROM p.byte_size)) THEN RAISE EXCEPTION 'denied';END IF;
 INSERT INTO p34_capture_v3.body_receipt VALUES(s,b,n) ON CONFLICT DO NOTHING;
 IF NOT EXISTS(SELECT 1 FROM p34_capture_v3.body_receipt WHERE capture_sha=s AND batch_sha=b AND verified_rows=n) THEN RAISE EXCEPTION 'denied';END IF;
 RETURN jsonb_build_object('capture_sha',s,'batch_sha',b,'verified_rows',n,'status','DORMANT_VERIFIED');
 EXCEPTION WHEN OTHERS THEN RAISE EXCEPTION 'complete transport denied' USING ERRCODE='P0001';END$$;
CREATE FUNCTION p34_capture_v3.rowset_digest(s p34_capture_v3.sha) RETURNS p34_capture_v3.sha LANGUAGE sql STABLE SET search_path=pg_catalog SET timezone='UTC' AS $$
SELECT encode(sha256(convert_to(jsonb_build_object('capture',(SELECT to_jsonb(t) FROM p34_capture_v3.capture t WHERE capture_sha=s),
 'threads',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id),'[]') FROM p34_capture_v3.thread t WHERE capture_sha=s),
 'messages',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id,message_id),'[]') FROM p34_capture_v3.message t WHERE capture_sha=s),
 'flat',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id,message_id),'[]') FROM p34_capture_v3.flat_observation t WHERE capture_sha=s),
 'pages',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id,page_no),'[]') FROM p34_capture_v3.page t WHERE capture_sha=s),
 'fragments',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id,page_no,ordinal),'[]') FROM p34_capture_v3.fragment t WHERE capture_sha=s),
 'attachments',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY conversation_id,message_id,metadata_sha),'[]') FROM p34_capture_v3.attachment_metadata t WHERE capture_sha=s),
 'plans',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY batch_sha,ordinal),'[]') FROM p34_capture_v3.body_plan t WHERE capture_sha=s),
 'bodies',(SELECT coalesce(jsonb_agg(to_jsonb(t)-'body_text' ORDER BY conversation_id,message_id),'[]') FROM p34_capture_v3.complete_body t WHERE capture_sha=s),
 'receipts',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY batch_sha),'[]') FROM p34_capture_v3.body_receipt t WHERE capture_sha=s))::text,'UTF8')),'hex')::p34_capture_v3.sha
$$;
CREATE FUNCTION p34_capture_v3.guard_seal() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE c p34_capture_v3.capture%ROWTYPE;BEGIN
 IF NOT p34_capture_v3.owner_only() OR current_setting('transaction_isolation')<>'serializable' THEN RAISE EXCEPTION 'denied';END IF;
 SELECT * INTO STRICT c FROM p34_capture_v3.capture WHERE capture_sha=NEW.capture_sha FOR UPDATE;
 IF NOT p34_capture_v3.metadata_parity(NEW.capture_sha) OR (SELECT count(*) FROM p34_capture_v3.complete_body WHERE capture_sha=NEW.capture_sha)<>c.expected_complete
 OR (SELECT count(*) FROM p34_capture_v3.body_receipt WHERE capture_sha=NEW.capture_sha)<>c.expected_batches
 OR EXISTS(SELECT 1 FROM p34_capture_v3.body_plan p LEFT JOIN p34_capture_v3.complete_body b USING(capture_sha,conversation_id,message_id) WHERE p.capture_sha=NEW.capture_sha AND (b.body_sha IS DISTINCT FROM p.expected_sha OR b.byte_size IS DISTINCT FROM p.byte_size))
 OR EXISTS(SELECT 1 FROM p34_capture_v3.body_receipt r WHERE r.capture_sha=NEW.capture_sha AND r.verified_rows<>(SELECT count(*) FROM p34_capture_v3.body_plan p WHERE p.capture_sha=r.capture_sha AND p.batch_sha=r.batch_sha))
 OR NEW.rowset_sha<>p34_capture_v3.rowset_digest(NEW.capture_sha) THEN RAISE EXCEPTION 'seal denied';END IF;
 RETURN NEW;END$$;
CREATE TRIGGER guard_seal BEFORE INSERT ON p34_capture_v3.owner_admission FOR EACH ROW EXECUTE FUNCTION p34_capture_v3.guard_seal();
-- Independent owner-only stage helper: fixed table registry, exact typed row equality, no arbitrary SQL/literal body input.
CREATE FUNCTION p34_capture_v3.stage_metadata(s p34_capture_v3.sha,t text,rows jsonb) RETURNS int LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE cols text; expected int;got int;BEGIN
 IF NOT p34_capture_v3.owner_only() THEN RAISE EXCEPTION 'denied';END IF;
 cols:=CASE t WHEN 'capture' THEN 'capture_sha,baseline_sha,manifest_sha,source_project,source_mode,expected_threads,expected_messages,expected_complete,expected_omitted,expected_pages,expected_fragments,expected_attachments,expected_batches'
 WHEN 'thread' THEN 'capture_sha,conversation_id,source_file_sha'
 WHEN 'message' THEN 'capture_sha,conversation_id,message_id,role,created_at,updated_at,content_state,observed_fragments'
 WHEN 'flat_observation' THEN 'capture_sha,conversation_id,message_id,source_ordinal,observed_version_sha,observed_sha,observed_bytes'
 WHEN 'page' THEN 'capture_sha,conversation_id,page_no,page_sha,chunk_sha,fragment_count'
 WHEN 'fragment' THEN 'capture_sha,conversation_id,message_id,page_no,ordinal,start_offset,end_offset,fragment_sha,fragment_bytes,omitted'
 WHEN 'attachment_metadata' THEN 'capture_sha,conversation_id,message_id,metadata_sha,byte_size'
 WHEN 'body_plan' THEN 'capture_sha,conversation_id,message_id,batch_sha,ordinal,expected_sha,byte_size' END;
 IF cols IS NULL OR rows IS NULL OR jsonb_typeof(rows)<>'array' OR octet_length(rows::text)>65536 THEN RAISE EXCEPTION 'denied';END IF;
 expected:=jsonb_array_length(rows);IF expected NOT BETWEEN 1 AND 20 OR EXISTS(SELECT 1 FROM jsonb_array_elements(rows) e WHERE jsonb_typeof(e)<>'object' OR e->>'capture_sha' IS DISTINCT FROM s::text OR NOT(e?&string_to_array(cols,',')) OR (SELECT count(*) FROM jsonb_object_keys(e))<>cardinality(string_to_array(cols,','))) OR (SELECT count(DISTINCT e) FROM jsonb_array_elements(rows)e)<>expected THEN RAISE EXCEPTION 'denied';END IF;
 EXECUTE format('INSERT INTO p34_capture_v3.%I(%s) SELECT %s FROM jsonb_populate_recordset(NULL::p34_capture_v3.%I,$1) ON CONFLICT DO NOTHING',t,cols,cols,t) USING rows;
 -- Incoming generated column excluded; compare complete typed record otherwise.
 EXECUTE format('SELECT count(*) FROM jsonb_populate_recordset(NULL::p34_capture_v3.%I,$1) x JOIN p34_capture_v3.%I y ON (to_jsonb(x)-$2)=(to_jsonb(y)-$2)',t,t) INTO got USING rows,CASE WHEN t='body_plan' THEN 'content_state' ELSE '__unused__' END;
 IF got<>expected THEN RAISE EXCEPTION 'metadata mismatch';END IF;RETURN got;
 EXCEPTION WHEN OTHERS THEN RAISE EXCEPTION 'metadata stage denied' USING ERRCODE='P0001';END$$;
REVOKE ALL ON ALL TABLES IN SCHEMA p34_capture_v3 FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p34_capture_v3 FROM PUBLIC;
