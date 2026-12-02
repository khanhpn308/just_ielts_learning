-- Hosted Candidate only: exact source-backed lexical batch authority.
-- No learner events, grants or approvals are created by this migration.
-- Apply as one transaction after runtime and rollback qualification.
DO $gate$
BEGIN
 IF current_user <> 'postgres' OR session_user <> 'postgres'
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)'::regprocedure AND md5(prosrc)='c97149b0978797a9cf72333a26d32683')
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_p03_private.project_p04(learner_private.learning_events,jsonb,boolean)'::regprocedure AND md5(prosrc)='5793a3b8a730cef933c43e3e29d5b365')
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_p065_private.serialize_capture()'::regprocedure AND md5(prosrc)='38a82af2536f418ac576cddb82149ff4')
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_p064_private.request_v1(jsonb,text,jsonb)'::regprocedure AND md5(prosrc)='d292ed449d77e1a7a1f4ed54a389e2ba')
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_p065_private.request_v1(jsonb,text,jsonb)'::regprocedure AND md5(prosrc)='1181b7aea53e5528c6d5a5b6a4d83980')
 OR NOT EXISTS (SELECT FROM learner_private.learner_profiles WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND revision=3)
 OR (SELECT count(*) FROM learner_private.learning_events)<>3
 OR (SELECT count(*) FROM learner_private.study_sessions)<>1
 OR EXISTS (SELECT FROM ielts_p03_private.synthetic_permissions WHERE can_write)
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 THEN RAISE EXCEPTION 'STUDY_LEXICAL_BASELINE_MISMATCH'; END IF;
END
$gate$;
CREATE SCHEMA ielts_r04_study AUTHORIZATION postgres;
REVOKE ALL ON SCHEMA ielts_r04_study FROM PUBLIC,anon,authenticated,service_role;
GRANT USAGE ON SCHEMA ielts_r04_study TO ielts_r04_ingress,ielts_r04_save,ielts_p063_authority,ielts_p065_executor;
CREATE TABLE ielts_r04_study.catalog (
 item_id text PRIMARY KEY, source jsonb NOT NULL UNIQUE, introduction jsonb NOT NULL UNIQUE,
 CHECK ((source->>'item_id'=item_id AND source->>'source_id'=item_id
   AND source->>'verification'='verified' AND introduction->>'kind' IN ('vocabulary','collocation')
   AND introduction->>'normalization_version'='lexical-nfkc-casefold-u15-v1') IS TRUE)
);
ALTER TABLE ielts_r04_study.catalog ENABLE ROW LEVEL SECURITY;
ALTER TABLE ielts_r04_study.catalog FORCE ROW LEVEL SECURITY;
CREATE POLICY catalog_admin ON ielts_r04_study.catalog FOR ALL TO postgres USING (true) WITH CHECK (true);
CREATE POLICY catalog_exact_read ON ielts_r04_study.catalog FOR SELECT TO ielts_r04_ingress,ielts_r04_save,ielts_p063_authority,ielts_p065_executor USING (true);
REVOKE ALL ON ielts_r04_study.catalog FROM PUBLIC,anon,authenticated,service_role;
GRANT SELECT ON ielts_r04_study.catalog TO ielts_r04_ingress,ielts_r04_save,ielts_p063_authority,ielts_p065_executor;
INSERT INTO ielts_r04_study.catalog
SELECT item_id, source, introduction FROM jsonb_to_recordset($registry$
[
  {
    "item_id": "COL-AUTH-ACA-001",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/collocations/topics/academic_language.json",
      "source_id": "COL-AUTH-ACA-001",
      "item_id": "COL-AUTH-ACA-001",
      "unit_key": "AVU-U037",
      "verification": "verified"
    },
    "introduction": {
      "expression": "exacerbate existing inequalities",
      "pos": "verb phrase",
      "sense_key": "worsen existing inequalities",
      "entry_key": "exacerbate existing inequalities|verb phrase|worsen existing inequalities",
      "normalized_expression": "exacerbate existing inequalities",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "collocation",
      "meaning_vi": "làm trầm trọng thêm những bất bình đẳng sẵn có",
      "schedule_requested": true
    }
  },
  {
    "item_id": "COL-AUTH-ACA-002",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/collocations/topics/academic_language.json",
      "source_id": "COL-AUTH-ACA-002",
      "item_id": "COL-AUTH-ACA-002",
      "unit_key": "AVU-U046",
      "verification": "verified"
    },
    "introduction": {
      "expression": "bridge the disparity between",
      "pos": "verb phrase",
      "sense_key": "narrow a disparity between groups",
      "entry_key": "bridge the disparity between|verb phrase|narrow a disparity between groups",
      "normalized_expression": "bridge the disparity between",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "collocation",
      "meaning_vi": "thu hẹp khoảng cách chênh lệch giữa hai nhóm/vùng",
      "schedule_requested": true
    }
  },
  {
    "item_id": "COL-AUTH-EDU-001",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/collocations/topics/education_and_learning.json",
      "source_id": "COL-AUTH-EDU-001",
      "item_id": "COL-AUTH-EDU-001",
      "unit_key": "IVU-65-U005",
      "verification": "verified"
    },
    "introduction": {
      "expression": "acquire knowledge of",
      "pos": "verb phrase",
      "sense_key": "gain knowledge of a specific field",
      "entry_key": "acquire knowledge of|verb phrase|gain knowledge of a specific field",
      "normalized_expression": "acquire knowledge of",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "collocation",
      "meaning_vi": "tiếp thu / tích lũy kiến thức về một lĩnh vực cụ thể",
      "schedule_requested": true
    }
  },
  {
    "item_id": "COL-AUTH-EDU-002",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/collocations/topics/education_and_learning.json",
      "source_id": "COL-AUTH-EDU-002",
      "item_id": "COL-AUTH-EDU-002",
      "unit_key": "ECI-ADV-U017",
      "verification": "verified"
    },
    "introduction": {
      "expression": "secure a place at university",
      "pos": "verb phrase",
      "sense_key": "obtain university admission",
      "entry_key": "secure a place at university|verb phrase|obtain university admission",
      "normalized_expression": "secure a place at university",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "collocation",
      "meaning_vi": "giành được một suất trúng tuyển vào đại học",
      "schedule_requested": true
    }
  },
  {
    "item_id": "COL-AUTH-EDU-004",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/collocations/topics/education_and_learning.json",
      "source_id": "COL-AUTH-EDU-004",
      "item_id": "COL-AUTH-EDU-004",
      "unit_key": "EVU-ADV-U001",
      "verification": "verified"
    },
    "introduction": {
      "expression": "cram for an exam",
      "pos": "verb phrase",
      "sense_key": "study intensively shortly before an examination",
      "entry_key": "cram for an exam|verb phrase|study intensively shortly before an examination",
      "normalized_expression": "cram for an exam",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "collocation",
      "meaning_vi": "học nhồi nhét trước kỳ thi",
      "schedule_requested": true
    }
  },
  {
    "item_id": "COL-AUTH-ENV-001",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/collocations/topics/environment_and_climate.json",
      "source_id": "COL-AUTH-ENV-001",
      "item_id": "COL-AUTH-ENV-001",
      "unit_key": "IVU-65-U015",
      "verification": "verified"
    },
    "introduction": {
      "expression": "mitigate the effects of",
      "pos": "verb phrase",
      "sense_key": "reduce harmful effects of a phenomenon",
      "entry_key": "mitigate the effects of|verb phrase|reduce harmful effects of a phenomenon",
      "normalized_expression": "mitigate the effects of",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "collocation",
      "meaning_vi": "giảm nhẹ tác động của (hiện tượng bất lợi)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "COL-AUTH-ENV-002",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/collocations/topics/environment_and_climate.json",
      "source_id": "COL-AUTH-ENV-002",
      "item_id": "COL-AUTH-ENV-002",
      "unit_key": "EVU-ADV-U033",
      "verification": "verified"
    },
    "introduction": {
      "expression": "shrink one's carbon footprint",
      "pos": "verb phrase",
      "sense_key": "reduce one's greenhouse gas emissions",
      "entry_key": "shrink one's carbon footprint|verb phrase|reduce one's greenhouse gas emissions",
      "normalized_expression": "shrink one's carbon footprint",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "collocation",
      "meaning_vi": "thu hẹp / cắt giảm dấu chân carbon",
      "schedule_requested": true
    }
  },
  {
    "item_id": "COL-AUTH-WRK-001",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/collocations/topics/work_and_careers.json",
      "source_id": "COL-AUTH-WRK-001",
      "item_id": "COL-AUTH-WRK-001",
      "unit_key": "ECI-INT-U030",
      "verification": "verified"
    },
    "introduction": {
      "expression": "hold a high-powered job",
      "pos": "verb phrase",
      "sense_key": "occupy an influential job",
      "entry_key": "hold a high-powered job|verb phrase|occupy an influential job",
      "normalized_expression": "hold a high-powered job",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "collocation",
      "meaning_vi": "nắm giữ một công việc vị thế cao / nhiều quyền hạn",
      "schedule_requested": true
    }
  },
  {
    "item_id": "COL-AUTH-WRK-004",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/collocations/topics/work_and_careers.json",
      "source_id": "COL-AUTH-WRK-004",
      "item_id": "COL-AUTH-WRK-004",
      "unit_key": "ECI-INT-U030",
      "verification": "verified"
    },
    "introduction": {
      "expression": "derive job satisfaction from",
      "pos": "verb phrase",
      "sense_key": "obtain work fulfilment from a cause",
      "entry_key": "derive job satisfaction from|verb phrase|obtain work fulfilment from a cause",
      "normalized_expression": "derive job satisfaction from",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "collocation",
      "meaning_vi": "tìm thấy sự hài lòng trong công việc từ điều gì đó",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-ACA-001",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/academic_language.json",
      "source_id": "VOC-AUTH-ACA-001",
      "item_id": "VOC-AUTH-ACA-001",
      "unit_key": "AVU-U042",
      "verification": "verified"
    },
    "introduction": {
      "expression": "empirically",
      "pos": "adverb",
      "sense_key": "based on observation or experiment",
      "entry_key": "empirically|adverb|based on observation or experiment",
      "normalized_expression": "empirically",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "một cách thực nghiệm / dựa trên quan sát và bằng chứng thực tế",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-ACA-002",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/academic_language.json",
      "source_id": "VOC-AUTH-ACA-002",
      "item_id": "VOC-AUTH-ACA-002",
      "unit_key": "AVU-U046",
      "verification": "verified"
    },
    "introduction": {
      "expression": "disparity",
      "pos": "noun",
      "sense_key": "unfair or significant difference",
      "entry_key": "disparity|noun|unfair or significant difference",
      "normalized_expression": "disparity",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "sự chênh lệch, bất bình đẳng rõ rệt",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-ACA-003",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/academic_language.json",
      "source_id": "VOC-AUTH-ACA-003",
      "item_id": "VOC-AUTH-ACA-003",
      "unit_key": "AVU-U037",
      "verification": "verified"
    },
    "introduction": {
      "expression": "exacerbate",
      "pos": "verb",
      "sense_key": "worsen an existing problem",
      "entry_key": "exacerbate|verb|worsen an existing problem",
      "normalized_expression": "exacerbate",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "làm trầm trọng thêm (một vấn đề vốn đã xấu)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-001",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "6d94fba4447b42eda8d2b9a782525a875258db16",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-001",
      "item_id": "VOC-AUTH-EDU-001",
      "unit_key": "EVU-ADV-U001",
      "verification": "verified"
    },
    "introduction": {
      "expression": "cram",
      "pos": "verb",
      "sense_key": "study intensively before exam",
      "entry_key": "cram|verb|study intensively before exam",
      "normalized_expression": "cram",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "học nhồi nhét (học dồn dập trong thời gian ngắn trước kỳ thi)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-002",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-002",
      "item_id": "VOC-AUTH-EDU-002",
      "unit_key": "EVU-ADV-U001",
      "verification": "verified"
    },
    "introduction": {
      "expression": "rote learning",
      "pos": "noun",
      "sense_key": "mechanical memorisation",
      "entry_key": "rote learning|noun|mechanical memorisation",
      "normalized_expression": "rote learning",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "học vẹt (học thuộc lòng máy móc mà không hiểu bản chất)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-003",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-003",
      "item_id": "VOC-AUTH-EDU-003",
      "unit_key": "IVU-65-U005",
      "verification": "verified"
    },
    "introduction": {
      "expression": "acquire knowledge",
      "pos": "phrase",
      "sense_key": "gain knowledge through learning",
      "entry_key": "acquire knowledge|phrase|gain knowledge through learning",
      "normalized_expression": "acquire knowledge",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "tiếp thu / tích lũy kiến thức qua học tập và trải nghiệm",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-004",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-004",
      "item_id": "VOC-AUTH-EDU-004",
      "unit_key": "IVU-65-U005",
      "verification": "verified"
    },
    "introduction": {
      "expression": "prior knowledge",
      "pos": "noun",
      "sense_key": "knowledge before new learning",
      "entry_key": "prior knowledge|noun|knowledge before new learning",
      "normalized_expression": "prior knowledge",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "kiến thức có trước / kiến thức nền tảng đã tích lũy",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-005",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-005",
      "item_id": "VOC-AUTH-EDU-005",
      "unit_key": "EVU-B2-U014",
      "verification": "verified"
    },
    "introduction": {
      "expression": "curriculum",
      "pos": "noun",
      "sense_key": "educational course of study",
      "entry_key": "curriculum|noun|educational course of study",
      "normalized_expression": "curriculum",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "chương trình giảng dạy / khung chương trình học",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-006",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-006",
      "item_id": "VOC-AUTH-EDU-006",
      "unit_key": "EVU-B2-U014",
      "verification": "verified"
    },
    "introduction": {
      "expression": "compulsory",
      "pos": "adjective",
      "sense_key": "mandatory by regulation",
      "entry_key": "compulsory|adjective|mandatory by regulation",
      "normalized_expression": "compulsory",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "bắt buộc (theo luật định hoặc quy định)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-007",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-007",
      "item_id": "VOC-AUTH-EDU-007",
      "unit_key": "IVU-65-U005",
      "verification": "verified"
    },
    "introduction": {
      "expression": "vocational",
      "pos": "adjective",
      "sense_key": "relating to career practical skills",
      "entry_key": "vocational|adjective|relating to career practical skills",
      "normalized_expression": "vocational",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "thuộc về học nghề / đào tạo kỹ năng nghề thực hành",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-008",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-008",
      "item_id": "VOC-AUTH-EDU-008",
      "unit_key": "EVU-B2-U014",
      "verification": "verified"
    },
    "introduction": {
      "expression": "continuous assessment",
      "pos": "noun",
      "sense_key": "periodic progressive evaluation",
      "entry_key": "continuous assessment|noun|periodic progressive evaluation",
      "normalized_expression": "continuous assessment",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "đánh giá quá trình (chấm điểm liên tục qua bài tập suốt khóa học)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-009",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-009",
      "item_id": "VOC-AUTH-EDU-009",
      "unit_key": "ECI-ADV-U017",
      "verification": "verified"
    },
    "introduction": {
      "expression": "secure a place",
      "pos": "phrase",
      "sense_key": "win admission to university",
      "entry_key": "secure a place|phrase|win admission to university",
      "normalized_expression": "secure a place",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "giành được một suất trúng tuyển (vào đại học/chương trình học)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-EDU-010",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/education_and_learning.json",
      "source_id": "VOC-AUTH-EDU-010",
      "item_id": "VOC-AUTH-EDU-010",
      "unit_key": "NB-PARA-PRAC-EDU",
      "verification": "verified"
    },
    "introduction": {
      "expression": "higher education",
      "pos": "noun",
      "sense_key": "tertiary level education",
      "entry_key": "higher education|noun|tertiary level education",
      "normalized_expression": "higher education",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "giáo dục đại học và sau đại học (bậc cao đẳng, đại học)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-ENV-001",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/environment_and_climate.json",
      "source_id": "VOC-AUTH-ENV-001",
      "item_id": "VOC-AUTH-ENV-001",
      "unit_key": "IVU-65-U015",
      "verification": "verified"
    },
    "introduction": {
      "expression": "mitigate",
      "pos": "verb",
      "sense_key": "make less severe",
      "entry_key": "mitigate|verb|make less severe",
      "normalized_expression": "mitigate",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "giảm nhẹ, làm dịu bớt (tác động tiêu cực/thiệt hại)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-ENV-002",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/environment_and_climate.json",
      "source_id": "VOC-AUTH-ENV-002",
      "item_id": "VOC-AUTH-ENV-002",
      "unit_key": "EVU-ADV-U033",
      "verification": "verified"
    },
    "introduction": {
      "expression": "carbon footprint",
      "pos": "noun",
      "sense_key": "total greenhouse gas emissions",
      "entry_key": "carbon footprint|noun|total greenhouse gas emissions",
      "normalized_expression": "carbon footprint",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "dấu chân carbon (tổng lượng khí thải nhà kính phát sinh)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-ENV-003",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/environment_and_climate.json",
      "source_id": "VOC-AUTH-ENV-003",
      "item_id": "VOC-AUTH-ENV-003",
      "unit_key": "AVU-U033",
      "verification": "verified"
    },
    "introduction": {
      "expression": "finite resources",
      "pos": "noun",
      "sense_key": "limited non-renewable supplies",
      "entry_key": "finite resources|noun|limited non-renewable supplies",
      "normalized_expression": "finite resources",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "tài nguyên hữu hạn (có giới hạn và có thể cạn kiệt)",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-WRK-001",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/work_and_careers.json",
      "source_id": "VOC-AUTH-WRK-001",
      "item_id": "VOC-AUTH-WRK-001",
      "unit_key": "ECI-INT-U030",
      "verification": "verified"
    },
    "introduction": {
      "expression": "high-powered job",
      "pos": "phrase",
      "sense_key": "an important and influential job",
      "entry_key": "high-powered job|phrase|an important and influential job",
      "normalized_expression": "high-powered job",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "công việc có vị thế cao / vị trí quản lý cấp cao nhiều trách nhiệm",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-WRK-002",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/work_and_careers.json",
      "source_id": "VOC-AUTH-WRK-002",
      "item_id": "VOC-AUTH-WRK-002",
      "unit_key": "ECI-INT-U030",
      "verification": "verified"
    },
    "introduction": {
      "expression": "embark on a career",
      "pos": "phrase",
      "sense_key": "start a new career",
      "entry_key": "embark on a career|phrase|start a new career",
      "normalized_expression": "embark on a career",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "bắt đầu dấn thân vào một con đường sự nghiệp",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-WRK-003",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/work_and_careers.json",
      "source_id": "VOC-AUTH-WRK-003",
      "item_id": "VOC-AUTH-WRK-003",
      "unit_key": "ECI-INT-U030",
      "verification": "verified"
    },
    "introduction": {
      "expression": "climb the career ladder",
      "pos": "phrase",
      "sense_key": "advance professionally through promotions",
      "entry_key": "climb the career ladder|phrase|advance professionally through promotions",
      "normalized_expression": "climb the career ladder",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "từng bước thăng tiến trên nấc thang sự nghiệp",
      "schedule_requested": true
    }
  },
  {
    "item_id": "VOC-AUTH-WRK-004",
    "source": {
      "ref_kind": "corpus",
      "repository": "khanhpn308/just_ielts_learning",
      "commit_sha": "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae",
      "source_path": "knowledge/vocabulary/topics/work_and_careers.json",
      "source_id": "VOC-AUTH-WRK-004",
      "item_id": "VOC-AUTH-WRK-004",
      "unit_key": "ECI-INT-U030",
      "verification": "verified"
    },
    "introduction": {
      "expression": "job satisfaction",
      "pos": "noun",
      "sense_key": "fulfilment from work",
      "entry_key": "job satisfaction|noun|fulfilment from work",
      "normalized_expression": "job satisfaction",
      "normalization_version": "lexical-nfkc-casefold-u15-v1",
      "kind": "vocabulary",
      "meaning_vi": "sự hài lòng với công việc",
      "schedule_requested": true
    }
  }
]

$registry$::jsonb) AS x(item_id text,source jsonb,introduction jsonb);
-- Existing source_refs remain untouched. Add exact authorized-original source
-- metadata only; this is not evidence of studying and creates no progress.
INSERT INTO learner_private.source_refs(learner_id,source_ref_id,ref_kind,repository,commit_sha,source_path,source_id,unit_key,item_id,verification)
SELECT '6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'::uuid,gen_random_uuid(),source->>'ref_kind',
 source->>'repository',source->>'commit_sha',source->>'source_path',source->>'source_id',source->>'unit_key',
 source->>'item_id','verified'::learner_private.verification
FROM ielts_r04_study.catalog c
WHERE NOT EXISTS(SELECT FROM learner_private.source_refs s WHERE s.learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'
 AND ielts_p03_private.source_document(s)=c.source);
CREATE FUNCTION ielts_r04_study.valid_event(e jsonb) RETURNS boolean
 LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog,pg_temp AS $fn$
 SELECT EXISTS(SELECT FROM ielts_r04_study.catalog c WHERE c.source=e->'source'
 AND e->>'policy_version'='learning-policy-v1' AND e->>'contract_version'='1'
 AND ((e->>'event_type'='ITEM_INTRODUCED' AND e->'payload'=c.introduction)
 OR (e->>'event_type'='ITEM_REENCOUNTERED' AND e->'payload'=
   jsonb_build_object('entry_key',c.introduction->>'entry_key','evidence_type','authored-reencounter'))))
$fn$;
REVOKE ALL ON FUNCTION ielts_r04_study.valid_event(jsonb) FROM PUBLIC,anon,authenticated,service_role;
GRANT EXECUTE ON FUNCTION ielts_r04_study.valid_event(jsonb) TO ielts_r04_ingress,ielts_r04_save,ielts_p063_authority,ielts_p065_executor;

-- Preserve the old evidence path. New client can only attest exact catalog
-- introduction/re-encounter, not assessments, corrections or imports.
GRANT ielts_p063_authority TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT CREATE ON SCHEMA ielts_p063_private TO ielts_p063_authority;
SET LOCAL ROLE ielts_p063_authority;
DO $patch$
DECLARE f regprocedure:='ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)'::regprocedure;
 original text:=pg_get_functiondef(f); patched text; old text;
BEGIN
 old:=$old$or captured->>'client' is distinct from 'p06-3-local-fixture'$old$;
 IF (length(original)-length(replace(original,old,'')))<>length(old) THEN RAISE EXCEPTION 'STUDY_ATTEST_CLIENT_ANCHOR'; END IF;
 patched:=replace(original,old,$new$or (captured->>'client' is distinct from 'p06-3-local-fixture' and not coalesce(
      session_user='ielts_r04_ingress' AND captured->>'client'='p06-7-chat-review-v1'
      AND captured->>'mode'='teaching' AND evidence->'eligible'='true'::jsonb
      AND ielts_r04_study.valid_event(event_doc),false))$new$);
 old:=$old$or captured->>'activity_ref' is distinct from
      (case when kind = 'ITEM_ASSESSED' then 'EX-AUTH-VOC-EDU-01:3' else 'VOC-AUTH-EDU-001' end)$old$;
 IF (length(patched)-length(replace(patched,old,'')))<>length(old) THEN RAISE EXCEPTION 'STUDY_ATTEST_ACTIVITY_ANCHOR'; END IF;
 patched:=replace(patched,old,$new$or (captured->>'activity_ref' is distinct from
      (case when kind = 'ITEM_ASSESSED' then 'EX-AUTH-VOC-EDU-01:3' else 'VOC-AUTH-EDU-001' end)
      AND not coalesce(captured->>'client'='p06-7-chat-review-v1'
        AND captured->>'activity_ref'=event_doc #>> '{source,item_id}',false))$new$);
 EXECUTE patched;
END
$patch$;
RESET ROLE;
REVOKE CREATE ON SCHEMA ielts_p063_private FROM ielts_p063_authority;
REVOKE ielts_p063_authority FROM postgres;

-- Proof preview and capture use the same PostgreSQL JSONB digest as P06.3.
-- Invoker-only: no bypass of the existing ingress context or attestation ACL.
CREATE FUNCTION ielts_r04_study.proofs(installation uuid, owner_id uuid, learning_session uuid,
 auth_session uuid, jwt_expiry bigint, records jsonb, capture boolean) RETURNS jsonb
 LANGUAGE plpgsql VOLATILE SECURITY INVOKER SET search_path=pg_catalog,pg_temp AS $proof$
DECLARE record_doc jsonb; obs jsonb; e jsonb; expected jsonb; result jsonb;
 refs jsonb:='[]'; ids text[]:='{}'; rev bigint; i integer:=0;
BEGIN
 IF session_user<>'ielts_r04_ingress'
 OR (owner_id,installation,learning_session) IS DISTINCT FROM
 ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'::uuid,'35a55b55-ab3e-4e32-a375-843ea602bdae'::uuid,'c1ced769-165e-49c4-89fd-3390ef970153'::uuid)
 OR ielts_p063_private.context_v1(installation,owner_id,learning_session,auth_session,jwt_expiry) IS NULL
 OR jsonb_typeof(records) IS DISTINCT FROM 'array' OR jsonb_array_length(records) NOT BETWEEN 1 AND 30
 OR octet_length(records::text)>120000 OR capture IS NULL THEN RAISE insufficient_privilege; END IF;
 rev:=(records #>> '{0,event,expected_revision}')::bigint;
 FOR record_doc IN SELECT value FROM jsonb_array_elements(records) LOOP
   obs:=record_doc->'observation'; e:=record_doc->'event';
   IF NOT ielts_r04_study.valid_event(e)
   OR obs->>'client' IS DISTINCT FROM 'p06-7-chat-review-v1'
   OR obs->>'mode' IS DISTINCT FROM 'teaching'
   OR obs->>'owner_id' IS DISTINCT FROM owner_id::text
   OR obs->>'installation_id' IS DISTINCT FROM installation::text
   OR obs->>'auth_session_id' IS DISTINCT FROM auth_session::text
   OR obs->>'session_id' IS DISTINCT FROM learning_session::text
   OR e->>'session_id' IS DISTINCT FROM learning_session::text
   OR obs->'source' IS DISTINCT FROM e->'source'
   OR obs->>'activity_ref' IS DISTINCT FROM e #>> '{source,item_id}'
   OR record_doc->'eligible' IS DISTINCT FROM 'true'::jsonb
   OR (e->>'expected_revision')::bigint IS DISTINCT FROM rev+i
   OR e->>'event_id' IS NULL OR e->>'event_id'=ANY(ids)
   OR obs->>'observation_id' IS NULL
   THEN RAISE insufficient_privilege; END IF;
   ids:=array_append(ids,e->>'event_id'); i:=i+1;
   expected:=jsonb_build_object('id',obs->>'observation_id',
     'event_digest',encode(sha256(convert_to(e::text,'UTF8')),'hex'),
     'evidence_digest',encode(sha256(convert_to(record_doc::text,'UTF8')),'hex'));
   IF capture THEN
     result:=ielts_p063_private.attest_v1(installation,owner_id,learning_session,auth_session,jwt_expiry,record_doc);
     IF NOT coalesce(result->>'status' IN ('VALIDATED','ALREADY_VALIDATED'),false)
       OR result #>> '{attestation,observation_id}' IS DISTINCT FROM expected->>'id'
       OR result #>> '{attestation,event_id}' IS DISTINCT FROM e->>'event_id'
       OR result #>> '{attestation,event_digest}' IS DISTINCT FROM expected->>'event_digest'
       OR result #>> '{attestation,evidence_digest}' IS DISTINCT FROM expected->>'evidence_digest'
     THEN RAISE EXCEPTION 'STUDY_ATTEST_BATCH_REJECTED' USING ERRCODE='42501'; END IF;
   END IF;
   refs:=refs||jsonb_build_array(expected);
 END LOOP;
 RETURN refs;
END
$proof$;
REVOKE ALL ON FUNCTION ielts_r04_study.proofs(uuid,uuid,uuid,uuid,bigint,jsonb,boolean) FROM PUBLIC,anon,authenticated,service_role;
GRANT EXECUTE ON FUNCTION ielts_r04_study.proofs(uuid,uuid,uuid,uuid,bigint,jsonb,boolean) TO ielts_r04_ingress;

-- Existing P04 reducer and SRS math are unchanged. Permit the distinct,
-- reviewed collocation kind only for the exact hosted owner/catalog.
DO $patch$
DECLARE f regprocedure:='ielts_p03_private.project_p04(learner_private.learning_events,jsonb,boolean)'::regprocedure;
 original text:=pg_get_functiondef(f); patched text; old text;
BEGIN
 old:=$old$or p->>'kind' <> 'vocabulary' then$old$;
 IF (length(original)-length(replace(original,old,'')))<>length(old) THEN RAISE EXCEPTION 'STUDY_PROJECT_KIND_ANCHOR'; END IF;
 patched:=replace(original,old,$new$or (p->>'kind' <> 'vocabulary' AND NOT (
      e.learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND p->>'kind'='collocation'
      AND ielts_r04_study.valid_event(document))) then$new$);
 old:=$old$and i.import_id is null and i.kind = 'vocabulary'$old$;
 IF (length(patched)-length(replace(patched,old,'')))<>length(old) THEN RAISE EXCEPTION 'STUDY_PROJECT_EXISTING_ANCHOR'; END IF;
 patched:=replace(patched,old,$new$and i.import_id is null and (i.kind = 'vocabulary' OR (
      e.learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND i.kind='collocation'
      AND ielts_r04_study.valid_event(document)))$new$);
 old:=$old$p->>'normalization_version', p->>'pos', p->>'sense_key', 'vocabulary', p->>'meaning_vi'$old$;
 IF (length(patched)-length(replace(patched,old,'')))<>length(old) THEN RAISE EXCEPTION 'STUDY_PROJECT_INSERT_ANCHOR'; END IF;
 patched:=replace(patched,old,$new$p->>'normalization_version', p->>'pos', p->>'sense_key', (p->>'kind')::learner_private.item_kind, p->>'meaning_vi'$new$);
 EXECUTE patched;
END
$patch$;
-- Owner lock in the existing attestation trigger also guards against capture
-- from an outdated owner revision. Exact retries reconcile before capture.
GRANT ielts_p065_executor TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT CREATE ON SCHEMA ielts_p065_private TO ielts_p065_executor;
SET LOCAL ROLE ielts_p065_executor;
DO $patch$
DECLARE f regprocedure:='ielts_p065_private.serialize_capture()'::regprocedure;
 original text:=pg_get_functiondef(f); old text; patched text;
BEGIN
 old:=$old$    next_state := case when coalesce((new.record->>'eligible')::boolean,false) then 'VALIDATED' else 'UNSUPPORTED' end;$old$;
 IF (length(original)-length(replace(original,old,'')))<>length(old) THEN RAISE EXCEPTION 'STUDY_CAPTURE_LOCK_ANCHOR'; END IF;
 patched:=replace(original,old,$new$    IF new.record #>> '{observation,client}'='p06-7-chat-review-v1' AND NOT EXISTS (
      SELECT FROM learner_private.learner_profiles p WHERE p.learner_id=new.owner_id
        AND (new.record #>> '{event,expected_revision}')::bigint BETWEEN p.revision AND p.revision+29
    ) THEN RAISE EXCEPTION 'STUDY_CAPTURE_REVISION_CHANGED' USING ERRCODE='42501'; END IF;
    next_state := case when coalesce((new.record->>'eligible')::boolean,false) then 'VALIDATED' else 'UNSUPPORTED' end;$new$);
 EXECUTE patched;
END
$patch$;
RESET ROLE;
REVOKE CREATE ON SCHEMA ielts_p065_private FROM ielts_p065_executor;
REVOKE ielts_p065_executor FROM postgres;

-- Exact separate insert policy, not a replacement of old pilot policy.
-- Existing P064/P065 still verify each attestation, revision, digest, and
-- approval claim under the owner lock. No direct event permission.
CREATE FUNCTION ielts_r04_study.valid_approval(s jsonb,b jsonb,r bigint) RETURNS boolean
 LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog,pg_temp AS $approve$
 SELECT coalesce(
   session_user='ielts_r04_save' AND r>=3
   AND (s->>'owner_id',s->>'installation_id',s->>'resource',s->>'client',b->>'session_id')=
     ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae','urn:ielts:r04:hosted-pilot','r04-native-qualification-v1','c1ced769-165e-49c4-89fd-3390ef970153')
   AND (s->>'jwt_expiry')::bigint>extract(epoch FROM statement_timestamp())
   AND b #>> '{manifest,operation}'='append_observations'
   AND b #>> '{manifest,session_status}'='active'
   AND b #> '{manifest,pending}'='[]'
   AND b ?& ARRAY['expected_activity_revision','expected_activity_digest']
   AND jsonb_array_length(b #> '{manifest,batches}')=1
   AND jsonb_array_length(b #> '{manifest,batches,0,document,events}') BETWEEN 1 AND 30
   AND jsonb_array_length(b #> '{manifest,required_event_ids}')=jsonb_array_length(b #> '{manifest,batches,0,document,events}')
   AND jsonb_array_length(b #> '{manifest,evidence}')=jsonb_array_length(b #> '{manifest,required_event_ids}')
   AND NOT EXISTS(SELECT FROM jsonb_array_elements(b #> '{manifest,batches,0,document,events}') WITH ORDINALITY a(e,i)
     WHERE NOT ielts_r04_study.valid_event(e)
       OR e->>'event_id' IS DISTINCT FROM (b #> '{manifest,required_event_ids}')->>(i::integer-1)
       OR e->>'event_id' IS DISTINCT FROM (b #> '{manifest,evidence}')->(i::integer-1)->>'event_id'
       OR (b #> '{manifest,evidence}')->(i::integer-1)->>'kind' IS DISTINCT FROM 'attestation'
       OR e->>'session_id' IS DISTINCT FROM b->>'session_id'
       OR (e->>'expected_revision')::bigint IS DISTINCT FROM r+i-1),
   false)
$approve$;
REVOKE ALL ON FUNCTION ielts_r04_study.valid_approval(jsonb,jsonb,bigint) FROM PUBLIC,anon,authenticated,service_role;
GRANT EXECUTE ON FUNCTION ielts_r04_study.valid_approval(jsonb,jsonb,bigint) TO ielts_r04_save;
CREATE POLICY exact_chat_study_lexical_insert ON ielts_r04_approval.approvals
 FOR INSERT TO ielts_r04_save WITH CHECK (consumed_xid IS NULL AND ielts_r04_study.valid_approval(scope,request_body,approved_revision));
DO $verify$
BEGIN
 IF (SELECT count(*) FROM ielts_r04_study.catalog)<>29
 OR (SELECT count(*) FROM ielts_r04_study.catalog WHERE introduction->>'kind'='collocation')<>9
 OR EXISTS (SELECT FROM ielts_r04_study.catalog c WHERE NOT EXISTS (
   SELECT FROM learner_private.source_refs s WHERE s.learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'
   AND ielts_p03_private.source_document(s)=c.source))
 OR (SELECT count(*) FROM learner_private.learning_events)<>3
 OR (SELECT revision FROM learner_private.learner_profiles WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d')<>3
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 OR has_schema_privilege('authenticated','ielts_r04_study','USAGE')
 OR has_function_privilege('authenticated','ielts_r04_study.proofs(uuid,uuid,uuid,uuid,bigint,jsonb,boolean)','EXECUTE')
 OR EXISTS(SELECT FROM pg_roles WHERE rolname IN ('ielts_p063_authority','ielts_p065_executor')
    AND pg_has_role('postgres',oid,'SET'))
 THEN RAISE EXCEPTION 'STUDY_LEXICAL_POSTCONDITION'; END IF;
END
$verify$;
