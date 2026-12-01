-- Read-only exact hosted enrollment audit.
SELECT
 (SELECT count(*) FROM ielts_p063_private.contexts) AS contexts,
 (SELECT count(*) FROM ielts_p064_private.enrollments) AS enrollments,
 (SELECT count(*) FROM learner_private.source_refs) AS source_refs,
 EXISTS(SELECT FROM ielts_p063_private.contexts c
 JOIN ielts_p064_private.enrollments e ON (e.learner_id,e.installation_id)=(c.owner_id,c.installation_id)
 WHERE c.owner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'
 AND c.installation_id='35a55b55-ab3e-4e32-a375-843ea602bdae' AND c.session_id='c1ced769-165e-49c4-89fd-3390ef970153'
 AND c.ingress='ielts_r04_ingress' AND c.timezone='Asia/Ho_Chi_Minh'
 AND e.resource='urn:ielts:r04:hosted-pilot' AND e.client='r04-native-qualification-v1'
 AND e.save_login='ielts_r04_save' AND e.settings_login='ielts_r04_settings_disabled') AS exact_binding,
 EXISTS(SELECT FROM learner_private.source_refs WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'
 AND source_ref_id='17921e8a-3fca-4d97-aad8-08d23edae6d9' AND commit_sha='6d94fba4447b42eda8d2b9a782525a875258db16'
 AND repository='khanhpn308/just_ielts_learning' AND ref_kind='corpus' AND verification='verified'
 AND source_path='knowledge/vocabulary/topics/education_and_learning.json'
 AND source_id='VOC-AUTH-EDU-001' AND item_id='VOC-AUTH-EDU-001' AND unit_key='EVU-ADV-U001') AS exact_source,
 (SELECT count(*) FROM ielts_p065_private.lab_owners) AS durable_owners,
 (SELECT count(*) FROM ielts_p064_private.consent) AS consent,
 (SELECT count(*) FROM ielts_p064_private.grants) AS grants,
 (SELECT count(*) FROM ielts_p063_private.attestations) AS attestations,
 (SELECT count(*) FROM ielts_p065_private.manifests) AS manifests,
 (SELECT count(*) FROM learner_private.study_sessions) AS sessions,
 (SELECT count(*) FROM learner_private.learning_events) AS events,
 (SELECT max(revision) FROM learner_private.learner_profiles) AS revision,
 (SELECT count(*) FROM ielts_p05_private.read_permits) AS read_permits,
 EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions WHERE can_write) AS synthetic_write,
 has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE') AS direct_write;
