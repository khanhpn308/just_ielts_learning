"""Apply one exact, test-only source edit to the detached R3 worktree."""
import os
from pathlib import Path
import sys
import subprocess

mode = sys.argv[1]
assert os.environ.get("R3_MUTATION_MODE") == mode
assert subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == "c71aed1ab9731ba5dbbce919eee270ea88bdbd38"
assert subprocess.run(["git", "symbolic-ref", "-q", "HEAD"], capture_output=True).returncode == 1
path = Path("supabase/migrations/20261130060000_p06_5_r3_session_activity.sql")
original = path.read_text()
if mode == "baseline":
    sys.exit(0)
def replace_in(source, start, end, old, new):
    assert source.count(start) == 1 and source.count(end) == 1
    a = source.index(start)
    b = source.index(end, a)
    section = source[a:b]
    assert section.count(old) == 1, "mutation anchor changed"
    return source[:a] + section.replace(old, new, 1) + source[b:]
if mode == "m1":
    mutated = replace_in(original, "  if operation = 'register' then", "  if progress_record.manifest_id is null then",
                         "         or jsonb_array_length(open_acts) > 0\n", "")
elif mode == "m2":
    mutated = replace_in(original, "create or replace function ielts_p065_private.verify_qualified_decision(", "alter function ielts_p065_private.verify_qualified_decision(",
                         "if confirmation->>'proposal_digest' is distinct from ielts_p064_private.digest_v1(proposal) then",
                         "if false then")
elif mode == "m3":
    mutated = replace_in(original, "  event := events->-1;\n  if event->>'event_type' = 'SESSION_CLOSED'", "  if profile.revision > 0 and not exists (",
                         "if event->>'event_type' = 'SESSION_CLOSED' and (",
                         "if false and event->>'event_type' = 'SESSION_CLOSED' and (")
else:
    raise ValueError("unknown mutation")
assert original != mutated
path.write_text(mutated)
changed = subprocess.check_output(["git", "diff", "--name-only"], text=True).splitlines()
assert changed == [str(path)]
print("MUTATION_APPLIED", mode, flush=True)
