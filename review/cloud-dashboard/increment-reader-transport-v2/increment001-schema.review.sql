-- REVIEW ONLY. New separate schema; no changes to p34 or project evidence.
CREATE SCHEMA p34_increment;
REVOKE ALL ON SCHEMA p34_increment FROM PUBLIC;
CREATE FUNCTION p34_increment.version_digest(cid text,mid text,role_name text,created_ms bigint,body_sha text,body_bytes integer,truncated boolean) RETURNS text LANGUAGE sql IMMUTABLE STRICT AS $$
 SELECT encode(sha256(convert_to('{"author_role":'||to_json(role_name)::text||',"body_sha256":'||to_json(body_sha)::text||',"body_utf8_bytes":'||body_bytes::text||',"connector_truncated":'||truncated::text||',"conversation_id":'||to_json(cid)::text||',"domain":"P34-OBSERVED-VERSION-V1","message_id":'||to_json(mid)::text||',"representation":"CONNECTOR_VISIBLE_TEXT","source_created_at_ms":'||created_ms::text||'}','UTF8')),'hex')
$$;
REVOKE ALL ON FUNCTION p34_increment.version_digest(text,text,text,bigint,text,integer,boolean) FROM PUBLIC;
CREATE TABLE p34_increment.capture(
 capture_id text PRIMARY KEY CHECK(capture_id ~ '^[0-9a-f]{64}$'),
 conversation_id text NOT NULL CHECK(conversation_id ~ '^[0-9a-f-]{36}$'),
 captured_title text NOT NULL CHECK(length(captured_title) BETWEEN 1 AND 240),
 capture_finished_at timestamptz NOT NULL,
 source_file_sha256 text NOT NULL CHECK(source_file_sha256 ~ '^[0-9a-f]{64}$'),
 cursor_archive_sha256 text NOT NULL CHECK(cursor_archive_sha256 ~ '^[0-9a-f]{64}$'),
 terminal_cursor_null boolean NOT NULL CHECK(terminal_cursor_null),
 non_null_boundaries integer NOT NULL CHECK(non_null_boundaries>=0),
 expected_messages integer NOT NULL CHECK(expected_messages>0 AND expected_messages<=5000),
 representation text NOT NULL CHECK(representation='CONNECTOR_VISIBLE_TEXT'),
 UNIQUE(capture_id,conversation_id)
);
CREATE TABLE p34_increment.stable_message(
 conversation_id text NOT NULL CHECK(conversation_id ~ '^[0-9a-f-]{36}$'),
 message_id text NOT NULL CHECK(length(message_id) BETWEEN 1 AND 200),
 author_role text NOT NULL CHECK(author_role IN ('user','assistant')),
 source_created_at_ms bigint NOT NULL CHECK(source_created_at_ms>0),
 PRIMARY KEY(conversation_id,message_id),
 UNIQUE(conversation_id,message_id,author_role,source_created_at_ms)
);
CREATE TABLE p34_increment.observation(
 conversation_id text NOT NULL,message_id text NOT NULL,
 observed_version_sha256 text NOT NULL CHECK(observed_version_sha256 ~ '^[0-9a-f]{64}$'),
 author_role text NOT NULL,source_created_at_ms bigint NOT NULL,
 body_text text NOT NULL,
 body_sha256 text NOT NULL CHECK(body_sha256 ~ '^[0-9a-f]{64}$'),
 body_utf8_bytes integer NOT NULL CHECK(body_utf8_bytes BETWEEN 1 AND 1048576),
 connector_truncated boolean NOT NULL,
 representation text NOT NULL CHECK(representation='CONNECTOR_VISIBLE_TEXT'),
 PRIMARY KEY(conversation_id,message_id,observed_version_sha256),
 FOREIGN KEY(conversation_id,message_id,author_role,source_created_at_ms) REFERENCES p34_increment.stable_message(conversation_id,message_id,author_role,source_created_at_ms),
 CHECK(octet_length(body_text)=body_utf8_bytes),
 CHECK(encode(sha256(convert_to(body_text,'UTF8')),'hex')=body_sha256),
 CHECK(p34_increment.version_digest(conversation_id,message_id,author_role,source_created_at_ms,body_sha256,body_utf8_bytes,connector_truncated)=observed_version_sha256)
);
CREATE TABLE p34_increment.capture_ref(
 capture_id text NOT NULL,conversation_id text NOT NULL,message_id text NOT NULL,observed_version_sha256 text NOT NULL,
 source_ordinal integer NOT NULL CHECK(source_ordinal>=0),
 connector_fragments integer NOT NULL CHECK(connector_fragments BETWEEN 1 AND 1000),
 PRIMARY KEY(capture_id,source_ordinal),
 UNIQUE(capture_id,conversation_id,message_id),
 FOREIGN KEY(capture_id,conversation_id) REFERENCES p34_increment.capture(capture_id,conversation_id),
 FOREIGN KEY(conversation_id,message_id,observed_version_sha256) REFERENCES p34_increment.observation(conversation_id,message_id,observed_version_sha256)
);
CREATE INDEX ON p34_increment.capture_ref(conversation_id,message_id,observed_version_sha256);
CREATE TABLE p34_increment.manifest(
 singleton boolean PRIMARY KEY CHECK(singleton),
 increment_fixture_sha256 text NOT NULL CHECK(increment_fixture_sha256 ~ '^[0-9a-f]{64}$'),
 source_archive_sha256 text NOT NULL CHECK(source_archive_sha256 ~ '^[0-9a-f]{64}$'),
 source_project_id text NOT NULL,
 capture_count int NOT NULL CHECK(capture_count>0),
 stable_message_count int NOT NULL CHECK(stable_message_count>0),
 version_count int NOT NULL CHECK(version_count>=stable_message_count),
 capture_ref_count int NOT NULL CHECK(capture_ref_count>=version_count),
 coverage_sha256 text NOT NULL CHECK(coverage_sha256 ~ '^[0-9a-f]{64}$')
);
CREATE TABLE p34_increment.admitted_capture(
 singleton boolean NOT NULL REFERENCES p34_increment.manifest(singleton),
 capture_id text PRIMARY KEY REFERENCES p34_increment.capture(capture_id)
);
-- Only independently admitted observations, one source-labelled row per DISTINCT visible version.
-- A later capture proves an observation, never an original upstream revision order.
CREATE VIEW p34_increment.verified_visible_nodes WITH (security_barrier=true) AS
WITH visible AS(
 SELECT o.*, c.capture_id,c.capture_finished_at,c.captured_title,r.connector_fragments,
  count(*) OVER(PARTITION BY o.conversation_id,o.message_id,o.observed_version_sha256) AS capture_count,
  row_number() OVER(PARTITION BY o.conversation_id,o.message_id,o.observed_version_sha256 ORDER BY c.capture_finished_at DESC,c.capture_id) pos
 FROM p34_increment.observation o JOIN p34_increment.capture_ref r USING(conversation_id,message_id,observed_version_sha256)
 JOIN p34_increment.capture c USING(capture_id,conversation_id)
 JOIN p34_increment.admitted_capture a USING(capture_id)
 JOIN p34_increment.manifest m USING(singleton)
 JOIN p34.runtime_identity i ON i.singleton=m.singleton AND i.source_sha256=m.source_archive_sha256 AND i.project_id=m.source_project_id
 WHERE octet_length(o.body_text)=o.body_utf8_bytes AND encode(sha256(convert_to(o.body_text,'UTF8')),'hex')=o.body_sha256
)
SELECT conversation_id,message_id,observed_version_sha256,author_role,source_created_at_ms,body_text,body_sha256,body_utf8_bytes,connector_truncated,representation,capture_id,capture_finished_at,captured_title,connector_fragments,capture_count,
 count(*) OVER(PARTITION BY conversation_id,message_id) AS visible_version_count
FROM visible WHERE pos=1;
REVOKE ALL ON ALL TABLES IN SCHEMA p34_increment FROM PUBLIC;
ALTER TABLE p34_increment.capture ENABLE ROW LEVEL SECURITY;
ALTER TABLE p34_increment.stable_message ENABLE ROW LEVEL SECURITY;
ALTER TABLE p34_increment.observation ENABLE ROW LEVEL SECURITY;
ALTER TABLE p34_increment.capture_ref ENABLE ROW LEVEL SECURITY;
ALTER TABLE p34_increment.manifest ENABLE ROW LEVEL SECURITY;
ALTER TABLE p34_increment.admitted_capture ENABLE ROW LEVEL SECURITY;
