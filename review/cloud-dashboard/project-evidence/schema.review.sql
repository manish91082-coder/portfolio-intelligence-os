-- Inert review schema; NOT a deployment migration. No live grants.
CREATE SCHEMA p34_project_evidence;
CREATE TABLE p34_project_evidence.manifest(
 singleton boolean PRIMARY KEY CHECK(singleton),
 mapping_manifest_sha256 text NOT NULL CHECK(mapping_manifest_sha256 ~ '^[0-9a-f]{64}$'),
 source_archive_sha256 text NOT NULL CHECK(source_archive_sha256 ~ '^[0-9a-f]{64}$'),
 source_project_id text NOT NULL CHECK(source_project_id ~ '^[a-z][a-z0-9-]{1,63}-[0-9]{8}$')
);
CREATE TABLE p34_project_evidence.approvals(
 project_id text NOT NULL CHECK(project_id ~ '^P([0-2][0-9]|3[0-4])$'),
 conversation_id text NOT NULL CHECK(length(conversation_id) BETWEEN 1 AND 200),
 decision_status text NOT NULL CHECK(decision_status IN ('APPROVED_PRIMARY','APPROVED_SECONDARY','REVIEW_REQUIRED','REJECTED')),
 retrieval_allowed boolean NOT NULL,
 decision_sha256 text NOT NULL CHECK(decision_sha256 ~ '^[0-9a-f]{64}$'),
 PRIMARY KEY(project_id,conversation_id),
 CHECK(NOT retrieval_allowed OR decision_status IN ('APPROVED_PRIMARY','APPROVED_SECONDARY'))
);
CREATE TABLE p34_project_evidence.source_refs(
 project_id text NOT NULL CHECK(project_id ~ '^P([0-2][0-9]|3[0-4])$'),
 conversation_id text NOT NULL CHECK(length(conversation_id) BETWEEN 1 AND 200),
 node_id text NOT NULL CHECK(length(node_id) BETWEEN 1 AND 200),
 author_role text NOT NULL CHECK(author_role IN ('user','assistant')),
 body_sha256 text NOT NULL CHECK(body_sha256 ~ '^[0-9a-f]{64}$'),
 occurrence_sha256 text NOT NULL CHECK(occurrence_sha256 ~ '^[0-9a-f]{64}$'),
 source_pack_sha256 text NOT NULL CHECK(source_pack_sha256 ~ '^[0-9a-f]{64}$'),
 source_shard_sha256 text NOT NULL CHECK(source_shard_sha256 ~ '^[0-9a-f]{64}$'),
 review_scope text NOT NULL CHECK(review_scope IN ('APPROVED_MAPPING_EVIDENCE','HISTORICAL_ONLY')),
 mapping_decision_sha256 text NOT NULL CHECK(mapping_decision_sha256 ~ '^[0-9a-f]{64}$'),
 CHECK(review_scope<>'APPROVED_MAPPING_EVIDENCE' OR author_role='user'),
 PRIMARY KEY(project_id,occurrence_sha256)
);
CREATE INDEX ON p34_project_evidence.source_refs(project_id,conversation_id,node_id,body_sha256,author_role);
CREATE VIEW p34_project_evidence.approved_mapping_counts WITH (security_barrier=true) AS
SELECT project_id,count(*) AS approved_conversation_mappings FROM p34_project_evidence.approvals
WHERE retrieval_allowed AND decision_status IN ('APPROVED_PRIMARY','APPROVED_SECONDARY') GROUP BY project_id;
-- Only refs that exactly match an approved conversation attribution and a migrated message's stored SHA/role.
-- No body payload in view; application must independently hash actual bytes before evidence display.
CREATE VIEW p34_project_evidence.approved_nodes WITH (security_barrier=true) AS
WITH matched AS (
 SELECT a.project_id,a.conversation_id,r.node_id,r.author_role,r.body_sha256,
 a.decision_status,a.decision_sha256,r.occurrence_sha256,r.source_pack_sha256,r.source_shard_sha256
 FROM p34_project_evidence.approvals a
 JOIN p34_project_evidence.source_refs r ON r.project_id=a.project_id AND r.conversation_id=a.conversation_id AND r.mapping_decision_sha256=a.decision_sha256
 JOIN p34.messages n ON n.conversation_id=r.conversation_id AND n.node_id=r.node_id AND n.author_role=r.author_role AND n.body_sha256=r.body_sha256
 WHERE r.review_scope='APPROVED_MAPPING_EVIDENCE' AND r.author_role='user' AND a.retrieval_allowed AND a.decision_status IN ('APPROVED_PRIMARY','APPROVED_SECONDARY')
), numbered AS (
 SELECT *,count(*) OVER(PARTITION BY project_id,conversation_id,node_id) AS ref_occurrences,
 row_number() OVER(PARTITION BY project_id,conversation_id,node_id ORDER BY occurrence_sha256) AS position
 FROM matched
)
SELECT project_id,conversation_id,node_id,author_role,body_sha256,decision_status,decision_sha256,occurrence_sha256,source_pack_sha256,source_shard_sha256,ref_occurrences
FROM numbered WHERE position=1;
