\set ON_ERROR_STOP on
set timezone = 'UTC';
set datestyle = 'ISO, YMD';
select format(
  'select %L,count(*),encode(sha256(convert_to(coalesce(string_agg(j::text,E''\\n'' order by j::text collate "C"),''''),''UTF8'')),''hex'')
   from (select to_jsonb(t) j from %I.%I t) records', schemaname || '.' || tablename, schemaname, tablename)
from pg_tables where schemaname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private','ielts_p04_private')
order by schemaname,tablename
\gexec
