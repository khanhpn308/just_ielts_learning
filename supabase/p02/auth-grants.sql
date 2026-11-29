-- Lab-only platform initialization. The Supabase Auth schema owner controls these grants.
grant usage on schema auth to ielts_learner_worker, ielts_p02_reader;
grant execute on function auth.uid() to ielts_learner_worker, ielts_p02_reader;
