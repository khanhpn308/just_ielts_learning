# syntax=docker/dockerfile:1
# Shared build image for the cloud MCP issuer and the existing native save engine.
# Not an authorization to expose the synthetic issuer.
FROM node:24-bookworm-slim AS node
FROM python:3.12-slim-bookworm AS runtime
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && apt-get update && apt-get install -y --no-install-recommends ca-certificates git \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pilot/chatgpt-issuer/package.json pilot/chatgpt-issuer/package-lock.json /app/pilot/chatgpt-issuer/
RUN cd /app/pilot/chatgpt-issuer && npm ci --ignore-scripts --no-audit --no-fund
COPY pilot/chatgpt-issuer/native-requirements.txt /app/pilot/chatgpt-issuer/
COPY supabase/p05/test-requirements.txt /app/supabase/p05/
COPY supabase/p06-1/requirements.txt /app/supabase/p06-1/
RUN python -m pip install --no-cache-dir -r pilot/chatgpt-issuer/native-requirements.txt -r supabase/p06-1/requirements.txt
COPY pilot/chatgpt-issuer/*.mjs pilot/chatgpt-issuer/*.py pilot/chatgpt-issuer/ui-pilot.html /app/pilot/chatgpt-issuer/
COPY tutor/p06-2/ /app/tutor/p06-2/
COPY tutor/p06-3/ /app/tutor/p06-3/
COPY tutor/p06-4/ /app/tutor/p06-4/
COPY tutor/p06-5/ /app/tutor/p06-5/
COPY tutor/p06-6/ /app/tutor/p06-6/
COPY supabase/p06-1/contract.py /app/supabase/p06-1/
COPY supabase/p04/lexical.py /app/supabase/p04/
COPY docs/learner-state/ /app/docs/learner-state/
COPY cloud-runtime/verify-runtime.py cloud-runtime/server.mjs cloud-runtime/test-server.mjs cloud-runtime/mcp-read.mjs cloud-runtime/test-mcp-read.mjs cloud-runtime/oidc-adapter.mjs cloud-runtime/oidc-storage.py cloud-runtime/test-oidc-adapter.mjs cloud-runtime/issuer.mjs cloud-runtime/native-read.mjs cloud-runtime/learning-context.mjs /app/cloud-runtime/
# Exact authored pilot dependencies; no .git, learner state, or whole corpus.
COPY indexes/vocabulary_index.json indexes/library_units.json /app/cloud-catalog/indexes/
COPY curriculum/tracks.json curriculum/topics.json /app/cloud-catalog/curriculum/
COPY curriculum/units/EVU-ADV.jsonl /app/cloud-catalog/curriculum/units/
COPY knowledge/vocabulary/topics/education_and_learning.json /app/cloud-catalog/knowledge/vocabulary/topics/
COPY knowledge/vocabulary/exercises/education_and_learning_practice.json /app/cloud-catalog/knowledge/vocabulary/exercises/
COPY knowledge/vocabulary/answer_keys/education_and_learning_keys.json /app/cloud-catalog/knowledge/vocabulary/answer_keys/
COPY cloud-runtime/pinned_catalog.py cloud-runtime/test_pinned_catalog.py /app/cloud-runtime/
COPY cloud-runtime/native-preflight.py cloud-runtime/native-preflight.mjs cloud-runtime/test_native_preflight.py cloud-runtime/test-native-preflight.mjs /app/cloud-runtime/
COPY cloud-runtime/borrowed_native.py cloud-runtime/recovery-read.py cloud-runtime/recovery-read.mjs cloud-runtime/test_recovery_read.py /app/cloud-runtime/
COPY cloud-runtime/continuation.py cloud-runtime/pilot-save.mjs cloud-runtime/test-pilot-save.mjs /app/cloud-runtime/
COPY indexes/collocations_index.json /app/cloud-catalog/indexes/collocations_index.json
COPY knowledge/vocabulary/topics/work_and_careers.json /app/cloud-catalog/knowledge/vocabulary/topics/work_and_careers.json
COPY knowledge/vocabulary/topics/environment_and_climate.json /app/cloud-catalog/knowledge/vocabulary/topics/environment_and_climate.json
COPY knowledge/vocabulary/topics/academic_language.json /app/cloud-catalog/knowledge/vocabulary/topics/academic_language.json
COPY knowledge/collocations/topics/academic_language.json /app/cloud-catalog/knowledge/collocations/topics/academic_language.json
COPY knowledge/collocations/topics/education_and_learning.json /app/cloud-catalog/knowledge/collocations/topics/education_and_learning.json
COPY knowledge/collocations/topics/environment_and_climate.json /app/cloud-catalog/knowledge/collocations/topics/environment_and_climate.json
COPY knowledge/collocations/topics/work_and_careers.json /app/cloud-catalog/knowledge/collocations/topics/work_and_careers.json
COPY curriculum/units/EVU-B2.jsonl /app/cloud-catalog/curriculum/units/EVU-B2.jsonl
COPY curriculum/units/ECI-INT.jsonl /app/cloud-catalog/curriculum/units/ECI-INT.jsonl
COPY curriculum/units/AVU.jsonl /app/cloud-catalog/curriculum/units/AVU.jsonl
COPY curriculum/units/ECI-ADV.jsonl /app/cloud-catalog/curriculum/units/ECI-ADV.jsonl
COPY curriculum/units/NB-PARA.jsonl /app/cloud-catalog/curriculum/units/NB-PARA.jsonl
COPY curriculum/units/IVU-65.jsonl /app/cloud-catalog/curriculum/units/IVU-65.jsonl
COPY cloud-runtime/study_catalog.py cloud-runtime/test_study_catalog.py cloud-runtime/study_save_plan.py cloud-runtime/test_study_save_plan.py /app/cloud-runtime/
COPY cloud-runtime/study_save.py cloud-runtime/test_study_save.py cloud-runtime/study_source_registry.json /app/cloud-runtime/
COPY cloud-runtime/study-save.mjs cloud-runtime/study-save.html cloud-runtime/test-study-save.mjs /app/cloud-runtime/
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/pilot/chatgpt-issuer:/app/supabase/p06-1:/app/supabase/p04:/app/tutor/p06-2:/app/tutor/p06-3:/app/tutor/p06-4:/app/tutor/p06-5:/app/tutor/p06-6
RUN ln -s /app/pilot/chatgpt-issuer/node_modules /app/cloud-runtime/node_modules \
 && useradd --create-home --uid 10001 ielts
USER 10001:10001
RUN python /app/cloud-runtime/verify-runtime.py \
 && cd /app/pilot/chatgpt-issuer && npm run check && node --test test_ui_pilot.mjs
RUN node --test /app/cloud-runtime/test-server.mjs /app/cloud-runtime/test-mcp-read.mjs /app/cloud-runtime/test-oidc-adapter.mjs
RUN node --check /app/cloud-runtime/issuer.mjs && node --check /app/cloud-runtime/native-read.mjs
# Fail the candidate build if any source blob or inherited semantic check fails.
RUN python /app/cloud-runtime/pinned_catalog.py /app/cloud-catalog \
 && python /app/cloud-runtime/test_pinned_catalog.py
RUN python /app/cloud-runtime/test_study_catalog.py && python /app/cloud-runtime/test_study_save_plan.py && python /app/cloud-runtime/test_study_save.py
RUN python /app/tutor/p06-6/test_session_recovery.py \
 && python /app/cloud-runtime/test_recovery_read.py \
 && python -c "from pathlib import Path; p=Path('/app/cloud-runtime/recovery-read.py'); compile(p.read_text(), str(p), 'exec')" \
 && node --check /app/cloud-runtime/recovery-read.mjs
RUN python /app/cloud-runtime/test_native_preflight.py \
 && python -c "import sys; sys.path.insert(0, '/app/cloud-runtime'); import continuation" \
 && node --test /app/cloud-runtime/test-native-preflight.mjs /app/cloud-runtime/test-pilot-save.mjs /app/cloud-runtime/test-study-save.mjs
EXPOSE 10000
CMD ["node", "/app/cloud-runtime/server.mjs"]
