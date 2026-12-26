
BEGIN;
CREATE SCHEMA p34_intelligence;
REVOKE ALL ON SCHEMA p34_intelligence FROM PUBLIC;
SET LOCAL search_path = pg_catalog,p34_intelligence;

CREATE TABLE p34_intelligence.manifest(
 singleton boolean PRIMARY KEY CHECK(singleton), source_project_id text NOT NULL,
 source_archive_sha256 text NOT NULL CHECK(source_archive_sha256 ~ '^[0-9a-f]{64}$'),
 mapping_manifest_sha256 text NOT NULL CHECK(mapping_manifest_sha256 ~ '^[0-9a-f]{64}$'),
 model_version text NOT NULL CHECK(model_version='p34-typed-v1'), as_of timestamptz NOT NULL
);
CREATE TABLE p34_intelligence.project(
 project_id text PRIMARY KEY CHECK(project_id ~ '^P([0-2][0-9]|3[0-4])$'),
 title text NOT NULL CHECK(length(title) BETWEEN 1 AND 200)
);
CREATE TABLE p34_intelligence.evidence(
 project_id text NOT NULL REFERENCES p34_intelligence.project,
 id text NOT NULL CHECK(id ~ '^[A-Za-z0-9_:-]{1,100}$'),
 conversation_id text NOT NULL, node_id text NOT NULL,
 body_sha256 text NOT NULL CHECK(body_sha256 ~ '^[0-9a-f]{64}$'),
 occurrence_sha256 text NOT NULL CHECK(occurrence_sha256 ~ '^[0-9a-f]{64}$'),
 decision_sha256 text NOT NULL CHECK(decision_sha256 ~ '^[0-9a-f]{64}$'),
 source_pack_sha256 text NOT NULL CHECK(source_pack_sha256 ~ '^[0-9a-f]{64}$'),
 source_shard_sha256 text NOT NULL CHECK(source_shard_sha256 ~ '^[0-9a-f]{64}$'),
 span_start integer NOT NULL CHECK(span_start>=1),
 span_length integer NOT NULL CHECK(span_length BETWEEN 1 AND 16000),
 excerpt_sha256 text NOT NULL CHECK(excerpt_sha256 ~ '^[0-9a-f]{64}$'),
 source_class text NOT NULL CHECK(source_class IN ('OWNER_STATEMENT','HISTORICAL_REPORT','VERIFIED_OBSERVATION','MODEL_INFERENCE')),
 observed_at timestamptz NOT NULL,
 PRIMARY KEY(project_id,id), UNIQUE(project_id,conversation_id,node_id,span_start,span_length)
);
CREATE TABLE p34_intelligence.entity(
 project_id text NOT NULL REFERENCES p34_intelligence.project,
 id text NOT NULL CHECK(id ~ '^[A-Za-z0-9_:-]{1,100}$'),
 kind text NOT NULL CHECK(kind IN ('PROJECT','TOPIC','CONVERSATION','EVIDENCE','CLAIM','DECISION','TASK','RESOURCE')),
 canonical_key text NOT NULL CHECK(length(canonical_key) BETWEEN 1 AND 200),
 revision integer NOT NULL CHECK(revision>0),
 title text NOT NULL CHECK(length(title) BETWEEN 1 AND 240),
 review_state text NOT NULL CHECK(review_state IN ('REVIEWED','CANDIDATE','REJECTED')),
 evidence_id text NOT NULL, valid_from timestamptz NOT NULL, valid_to timestamptz,
 PRIMARY KEY(project_id,id), UNIQUE(project_id,kind,canonical_key,revision),
 FOREIGN KEY(project_id,evidence_id) REFERENCES p34_intelligence.evidence,
 CHECK(valid_to IS NULL OR valid_to>valid_from)
);
CREATE TABLE p34_intelligence.claim(
 project_id text NOT NULL, entity_id text NOT NULL, subject_key text NOT NULL,
 predicate_key text NOT NULL, scope_key text NOT NULL, unit_key text NOT NULL,
 value_normalized text NOT NULL CHECK(length(value_normalized) BETWEEN 1 AND 240),
 PRIMARY KEY(project_id,entity_id), FOREIGN KEY(project_id,entity_id) REFERENCES p34_intelligence.entity
);
CREATE TABLE p34_intelligence.decision(
 project_id text NOT NULL, entity_id text NOT NULL, disposition text NOT NULL CHECK(disposition IN ('ACCEPTED','REJECTED','PENDING','WITHDRAWN')),
 owner_authored boolean NOT NULL,
 PRIMARY KEY(project_id,entity_id), FOREIGN KEY(project_id,entity_id) REFERENCES p34_intelligence.entity
);
CREATE TABLE p34_intelligence.task(
 project_id text NOT NULL,entity_id text NOT NULL,
 status text NOT NULL CHECK(status IN ('OPEN','IN_PROGRESS','BLOCKED','DONE')),
 next_action text NOT NULL CHECK(length(next_action) BETWEEN 1 AND 500),
 approval_gate text NOT NULL CHECK(approval_gate IN ('NONE','OWNER','EXTERNAL','UNKNOWN')),
 due_at timestamptz,
 PRIMARY KEY(project_id,entity_id),FOREIGN KEY(project_id,entity_id) REFERENCES p34_intelligence.entity
);
CREATE TABLE p34_intelligence.edge(
 project_id text NOT NULL, from_id text NOT NULL,
 to_project_id text NOT NULL, to_id text NOT NULL,
 kind text NOT NULL CHECK(kind IN ('BELONGS_TO','HAS_EVIDENCE','SUPPORTS','CONTRADICTS','SUPERSEDES','DEPENDS_ON','RELATED_TO','REQUIRES_REVIEW')),
 evidence_id text NOT NULL,
 review_state text NOT NULL CHECK(review_state IN ('REVIEWED','CANDIDATE','REJECTED')),
 PRIMARY KEY(project_id,from_id,to_project_id,to_id,kind),
 FOREIGN KEY(project_id,from_id) REFERENCES p34_intelligence.entity,
 FOREIGN KEY(to_project_id,to_id) REFERENCES p34_intelligence.entity,
 FOREIGN KEY(project_id,evidence_id) REFERENCES p34_intelligence.evidence,
 CHECK((project_id,from_id)<>(to_project_id,to_id)),
 CHECK(project_id=to_project_id OR (kind='RELATED_TO' AND review_state='REVIEWED'))
);
CREATE TABLE p34_intelligence.seal(
 singleton boolean PRIMARY KEY CHECK(singleton), projection_sha256 text NOT NULL CHECK(projection_sha256 ~ '^[0-9a-f]{64}$'),
 FOREIGN KEY(singleton) REFERENCES p34_intelligence.manifest
);

CREATE FUNCTION p34_intelligence.verify_source() RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT EXISTS(
 SELECT 1 FROM p34_intelligence.manifest m
 JOIN p34.runtime_identity r ON r.singleton=m.singleton AND r.project_id=m.source_project_id AND r.source_sha256=m.source_archive_sha256
 JOIN p34_project_evidence.manifest e ON e.singleton=m.singleton AND e.source_project_id=m.source_project_id AND e.source_archive_sha256=m.source_archive_sha256 AND e.mapping_manifest_sha256=m.mapping_manifest_sha256
 WHERE m.singleton)
 AND (SELECT count(*) FROM p34.runtime_identity)=1 AND (SELECT count(*) FROM p34_project_evidence.manifest)=1
$$;
CREATE FUNCTION p34_intelligence.verify_evidence(p p34_intelligence.evidence) RETURNS boolean LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT p34_intelligence.verify_source() AND EXISTS(
 SELECT 1 FROM p34_project_evidence.approved_nodes v JOIN p34.messages n
 ON n.conversation_id=v.conversation_id AND n.node_id=v.node_id
 AND n.author_role=v.author_role AND n.body_sha256=v.body_sha256
 WHERE v.project_id=p.project_id AND v.conversation_id=p.conversation_id AND v.node_id=p.node_id
 AND v.author_role='user' AND v.decision_status IN ('APPROVED_PRIMARY','APPROVED_SECONDARY')
 AND v.body_sha256=p.body_sha256 AND v.occurrence_sha256=p.occurrence_sha256
 AND v.decision_sha256=p.decision_sha256 AND v.source_pack_sha256=p.source_pack_sha256
 AND v.source_shard_sha256=p.source_shard_sha256 AND v.ref_occurrences>0
 AND octet_length(n.body_text)<=1048576 AND encode(sha256(convert_to(n.body_text,'UTF8')),'hex')=p.body_sha256
 AND char_length(n.body_text)>=p.span_start+p.span_length-1
 AND encode(sha256(convert_to(substring(n.body_text from p.span_start for p.span_length),'UTF8')),'hex')=p.excerpt_sha256
 )
$$;
CREATE FUNCTION p34_intelligence.guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 DECLARE a p34_intelligence.entity; b p34_intelligence.entity; src p34_intelligence.evidence;
 BEGIN
 PERFORM pg_advisory_xact_lock(27134001);
 IF TG_OP<>'INSERT' OR EXISTS(SELECT 1 FROM p34_intelligence.seal) THEN RAISE EXCEPTION 'immutable projection'; END IF;
 IF TG_TABLE_NAME='manifest' THEN RETURN NEW; END IF;
 IF NOT p34_intelligence.verify_source() THEN RAISE EXCEPTION 'source binding invalid'; END IF;
 IF TG_TABLE_NAME='project' THEN
  IF NOT EXISTS(SELECT 1 FROM p34.project_registry WHERE project_id=NEW.project_id) THEN RAISE EXCEPTION 'unknown project'; END IF;
 ELSIF TG_TABLE_NAME='evidence' THEN
  IF NOT p34_intelligence.verify_evidence(NEW) THEN RAISE EXCEPTION 'evidence binding invalid'; END IF;
 ELSIF TG_TABLE_NAME IN ('claim','decision','task') THEN
  SELECT * INTO a FROM p34_intelligence.entity WHERE project_id=NEW.project_id AND id=NEW.entity_id;
  IF a.kind IS DISTINCT FROM upper(TG_TABLE_NAME) THEN RAISE EXCEPTION 'wrong entity type'; END IF;
  IF TG_TABLE_NAME='decision' THEN
   SELECT * INTO src FROM p34_intelligence.evidence WHERE project_id=a.project_id AND id=a.evidence_id;
   IF NEW.owner_authored AND src.source_class<>'OWNER_STATEMENT' THEN RAISE EXCEPTION 'owner authority not established'; END IF;
   IF NEW.disposition<>'PENDING' AND (NOT NEW.owner_authored OR a.review_state<>'REVIEWED') THEN RAISE EXCEPTION 'decision remains inert'; END IF;
  END IF;
 ELSIF TG_TABLE_NAME='edge' THEN
  SELECT * INTO a FROM p34_intelligence.entity WHERE project_id=NEW.project_id AND id=NEW.from_id;
  SELECT * INTO b FROM p34_intelligence.entity WHERE project_id=NEW.to_project_id AND id=NEW.to_id;
  IF NEW.review_state='REVIEWED' AND (a.review_state<>'REVIEWED' OR b.review_state<>'REVIEWED') THEN RAISE EXCEPTION 'reviewed edge requires reviewed endpoints'; END IF;
  IF NEW.kind='SUPERSEDES' AND (a.kind<>b.kind OR a.canonical_key<>b.canonical_key OR a.revision<=b.revision OR a.valid_from<=b.valid_from) THEN RAISE EXCEPTION 'invalid supersession'; END IF;
  IF NEW.kind='DEPENDS_ON' THEN
   IF a.kind<>'TASK' OR b.kind NOT IN ('TASK','DECISION') THEN RAISE EXCEPTION 'invalid task dependency'; END IF;
   IF EXISTS(WITH RECURSIVE dep(id) AS (SELECT NEW.to_id UNION SELECT e.to_id FROM p34_intelligence.edge e JOIN dep d ON e.from_id=d.id WHERE e.project_id=NEW.project_id AND e.to_project_id=NEW.project_id AND e.kind='DEPENDS_ON') SELECT 1 FROM dep WHERE id=NEW.from_id) THEN RAISE EXCEPTION 'dependency cycle'; END IF;
  END IF;
 END IF;
 RETURN NEW;
 END
$$;
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['manifest','project','evidence','entity','claim','decision','task','edge'] LOOP
 EXECUTE format('CREATE TRIGGER immutable BEFORE INSERT OR UPDATE OR DELETE ON p34_intelligence.%I FOR EACH ROW EXECUTE FUNCTION p34_intelligence.guard()',t);
 END LOOP;
END $$;

-- Canonical jsonb serialization and stable order for v1; validate same PostgreSQL runtime on commission.
CREATE FUNCTION p34_intelligence.projection_digest() RETURNS text LANGUAGE sql STABLE SET search_path=pg_catalog SET timezone='UTC' AS $$
 SELECT encode(sha256(convert_to(jsonb_build_object(
 'manifest',(SELECT to_jsonb(x) FROM p34_intelligence.manifest x),
 'project',(SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY project_id),'[]'::jsonb) FROM p34_intelligence.project x),
 'evidence',(SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY project_id,id),'[]'::jsonb) FROM p34_intelligence.evidence x),
 'entity',(SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY project_id,id),'[]'::jsonb) FROM p34_intelligence.entity x),
 'claim',(SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY project_id,entity_id),'[]'::jsonb) FROM p34_intelligence.claim x),
 'decision',(SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY project_id,entity_id),'[]'::jsonb) FROM p34_intelligence.decision x),
 'task',(SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY project_id,entity_id),'[]'::jsonb) FROM p34_intelligence.task x),
 'edge',(SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY project_id,from_id,to_project_id,to_id,kind),'[]'::jsonb) FROM p34_intelligence.edge x)
 )::text,'UTF8')),'hex')
$$;
CREATE FUNCTION p34_intelligence.guard_seal() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
 PERFORM pg_advisory_xact_lock(27134001);
 IF TG_OP<>'INSERT' OR NOT p34_intelligence.verify_source() OR NEW.projection_sha256 IS DISTINCT FROM p34_intelligence.projection_digest() OR EXISTS(SELECT 1 FROM p34_intelligence.evidence e WHERE NOT p34_intelligence.verify_evidence(e)) THEN RAISE EXCEPTION 'projection seal invalid'; END IF;
 IF EXISTS(SELECT 1 FROM p34_intelligence.entity e WHERE (e.kind='CLAIM' AND NOT EXISTS(SELECT 1 FROM p34_intelligence.claim c WHERE (c.project_id,c.entity_id)=(e.project_id,e.id))) OR (e.kind='DECISION' AND NOT EXISTS(SELECT 1 FROM p34_intelligence.decision d WHERE (d.project_id,d.entity_id)=(e.project_id,e.id))) OR (e.kind='TASK' AND NOT EXISTS(SELECT 1 FROM p34_intelligence.task t WHERE (t.project_id,t.entity_id)=(e.project_id,e.id)))) THEN RAISE EXCEPTION 'untyped extension missing'; END IF;
 RETURN NEW;
 END
$$;
CREATE TRIGGER immutable BEFORE INSERT OR UPDATE OR DELETE ON p34_intelligence.seal FOR EACH ROW EXECUTE FUNCTION p34_intelligence.guard_seal();

CREATE VIEW p34_intelligence._verified_evidence WITH (security_barrier=true) AS SELECT e.* FROM p34_intelligence.evidence e
 JOIN p34_project_evidence.approved_nodes v ON v.project_id=e.project_id AND v.conversation_id=e.conversation_id AND v.node_id=e.node_id
 JOIN p34.messages n ON n.conversation_id=v.conversation_id AND n.node_id=v.node_id AND n.author_role=v.author_role AND n.body_sha256=v.body_sha256
 WHERE v.author_role='user' AND v.decision_status IN ('APPROVED_PRIMARY','APPROVED_SECONDARY')
 AND v.body_sha256=e.body_sha256 AND v.occurrence_sha256=e.occurrence_sha256 AND v.decision_sha256=e.decision_sha256
 AND v.source_pack_sha256=e.source_pack_sha256 AND v.source_shard_sha256=e.source_shard_sha256 AND v.ref_occurrences>0
 AND octet_length(n.body_text)<=1048576 AND encode(sha256(convert_to(n.body_text,'UTF8')),'hex')=e.body_sha256
 AND char_length(n.body_text)>=e.span_start+e.span_length-1
 AND encode(sha256(convert_to(substring(n.body_text from e.span_start for e.span_length),'UTF8')),'hex')=e.excerpt_sha256;
CREATE VIEW p34_intelligence.v_manifest WITH (security_barrier=true) AS
 SELECT m.*,s.projection_sha256 FROM p34_intelligence.manifest m JOIN p34_intelligence.seal s USING(singleton)
 JOIN p34.runtime_identity r ON r.singleton=m.singleton AND r.project_id=m.source_project_id AND r.source_sha256=m.source_archive_sha256
 JOIN p34_project_evidence.manifest em ON em.singleton=m.singleton AND em.source_project_id=m.source_project_id AND em.source_archive_sha256=m.source_archive_sha256 AND em.mapping_manifest_sha256=m.mapping_manifest_sha256
 WHERE (SELECT count(*) FROM p34.runtime_identity)=1 AND (SELECT count(*) FROM p34_project_evidence.manifest)=1
 AND NOT EXISTS (SELECT 1 FROM p34_intelligence.evidence e WHERE (SELECT count(*) FROM p34_intelligence._verified_evidence v WHERE (v.project_id,v.id)=(e.project_id,e.id))<>1);
CREATE VIEW p34_intelligence.v_projects WITH (security_barrier=true) AS
 SELECT p.* FROM p34_intelligence.project p CROSS JOIN p34_intelligence.v_manifest;
CREATE VIEW p34_intelligence.v_evidence WITH (security_barrier=true) AS
 SELECT e.* FROM p34_intelligence._verified_evidence e CROSS JOIN p34_intelligence.v_manifest;
CREATE VIEW p34_intelligence.v_entities WITH (security_barrier=true) AS
 SELECT x.* FROM p34_intelligence.entity x JOIN p34_intelligence.v_evidence e ON (e.project_id,e.id)=(x.project_id,x.evidence_id)
 WHERE x.review_state='REVIEWED';
CREATE VIEW p34_intelligence.v_edges WITH (security_barrier=true) AS
 SELECT x.* FROM p34_intelligence.edge x JOIN p34_intelligence.v_evidence e ON (e.project_id,e.id)=(x.project_id,x.evidence_id)
 JOIN p34_intelligence.v_entities a ON (a.project_id,a.id)=(x.project_id,x.from_id)
 JOIN p34_intelligence.v_entities b ON (b.project_id,b.id)=(x.to_project_id,x.to_id)
 WHERE x.review_state='REVIEWED';
CREATE VIEW p34_intelligence.v_decisions WITH (security_barrier=true) AS
 SELECT e.*,d.disposition,d.owner_authored FROM p34_intelligence.v_entities e JOIN p34_intelligence.decision d ON (d.project_id,d.entity_id)=(e.project_id,e.id);

CREATE VIEW p34_intelligence._current_entities WITH (security_barrier=true) AS
 SELECT e.* FROM p34_intelligence.v_entities e CROSS JOIN p34_intelligence.v_manifest m
 WHERE e.valid_from<=m.as_of AND (e.valid_to IS NULL OR e.valid_to>m.as_of)
 AND NOT EXISTS(SELECT 1 FROM p34_intelligence.v_edges s JOIN p34_intelligence.v_entities newer
 ON (newer.project_id,newer.id)=(s.project_id,s.from_id)
 WHERE s.kind='SUPERSEDES' AND (s.to_project_id,s.to_id)=(e.project_id,e.id) AND newer.valid_from<=m.as_of);
CREATE VIEW p34_intelligence.v_tasks WITH (security_barrier=true) AS
 SELECT e.*,t.status,t.next_action,t.approval_gate,t.due_at,
 (t.status<>'DONE' AND (t.approval_gate<>'NONE' OR t.status='BLOCKED'
 OR NOT EXISTS(SELECT 1 FROM p34_intelligence._current_entities c WHERE (c.project_id,c.id)=(e.project_id,e.id)) OR EXISTS(
  SELECT 1 FROM p34_intelligence.v_edges d WHERE (d.project_id,d.from_id)=(e.project_id,e.id) AND d.kind='DEPENDS_ON'
  AND NOT (EXISTS(SELECT 1 FROM p34_intelligence.task b JOIN p34_intelligence._current_entities current ON (current.project_id,current.id)=(b.project_id,b.entity_id)
   WHERE (b.project_id,b.entity_id)=(d.to_project_id,d.to_id) AND b.status='DONE') OR
  EXISTS(SELECT 1 FROM p34_intelligence.v_decisions b JOIN p34_intelligence._current_entities current ON (current.project_id,current.id)=(b.project_id,b.id)
  WHERE (b.project_id,b.id)=(d.to_project_id,d.to_id) AND b.disposition='ACCEPTED' AND b.owner_authored))))) AS blocked
 FROM p34_intelligence.v_entities e JOIN p34_intelligence.task t ON (t.project_id,t.entity_id)=(e.project_id,e.id);
CREATE VIEW p34_intelligence.v_contradictions WITH (security_barrier=true) AS
 SELECT a.project_id,a.entity_id AS left_id,b.entity_id AS right_id,a.subject_key,a.predicate_key,a.scope_key,a.unit_key,
 a.value_normalized AS left_value,b.value_normalized AS right_value,'REVIEW_REQUIRED'::text AS state
 FROM p34_intelligence.claim a JOIN p34_intelligence.claim b ON a.project_id=b.project_id AND a.entity_id<b.entity_id
 AND (a.subject_key,a.predicate_key,a.scope_key,a.unit_key)=(b.subject_key,b.predicate_key,b.scope_key,b.unit_key)
 AND a.value_normalized<>b.value_normalized
 JOIN p34_intelligence.entity x ON (x.project_id,x.id)=(a.project_id,a.entity_id)
 JOIN p34_intelligence.entity y ON (y.project_id,y.id)=(b.project_id,b.entity_id)
 JOIN p34_intelligence.v_evidence ex ON (ex.project_id,ex.id)=(x.project_id,x.evidence_id)
 JOIN p34_intelligence.v_evidence ey ON (ey.project_id,ey.id)=(y.project_id,y.evidence_id)
 WHERE x.review_state<>'REJECTED' AND y.review_state<>'REJECTED'
 AND tstzrange(x.valid_from,x.valid_to,'[)') && tstzrange(y.valid_from,y.valid_to,'[)')
 AND NOT EXISTS (SELECT 1 FROM p34_intelligence.v_edges s WHERE s.kind='SUPERSEDES'
 AND ((s.from_id=x.id AND s.to_id=y.id) OR(s.from_id=y.id AND s.to_id=x.id)) AND s.project_id=a.project_id);
CREATE VIEW p34_intelligence.v_review_queue WITH (security_barrier=true) AS
 SELECT x.project_id,x.id,x.kind,x.title,x.evidence_id,x.review_state FROM p34_intelligence.entity x
 JOIN p34_intelligence.v_evidence e ON (e.project_id,e.id)=(x.project_id,x.evidence_id) WHERE x.review_state='CANDIDATE';

CREATE VIEW p34_intelligence.v_review_edges WITH (security_barrier=true) AS
 SELECT x.* FROM p34_intelligence.edge x JOIN p34_intelligence.v_evidence e ON (e.project_id,e.id)=(x.project_id,x.evidence_id)
 WHERE x.review_state='CANDIDATE';
CREATE FUNCTION p34_intelligence.deny_truncate() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$ BEGIN RAISE EXCEPTION 'immutable projection'; END $$;
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['manifest','project','evidence','entity','claim','decision','task','edge','seal'] LOOP
 EXECUTE format('CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON p34_intelligence.%I FOR EACH STATEMENT EXECUTE FUNCTION p34_intelligence.deny_truncate()',t);
 END LOOP;
END $$;
-- No reader grant or runtime activation in this migration. Commission separately on approved role.
REVOKE ALL ON ALL TABLES IN SCHEMA p34_intelligence FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p34_intelligence FROM PUBLIC;
COMMIT;
