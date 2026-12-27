-- Future separately approved exact isolated rollback, after scope/owner/rowset/dependency verification. Nothing executed now. No CASCADE.
DROP TABLE p34_userarchive_review.original_duplicate_ref;
DROP TABLE p34_userarchive_review.attachment_observation;
DROP TABLE p34_userarchive_review.fragment_occurrence;
DROP TABLE p34_userarchive_review.source_fragment;
DROP TABLE p34_userarchive_review.source_version;
DROP TABLE p34_userarchive_review.source_page;
DROP TABLE p34_userarchive_review.source_thread;
DROP TABLE p34_userarchive_review.snapshot;
DROP FUNCTION p34_userarchive_review.reject_mutation();
DROP SCHEMA p34_userarchive_review;
