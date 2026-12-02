# Security and privacy qualification

The worker verifies private repository visibility, independent ownership, numeric repo ID, trusted default ref, sender and owner actor. It rechecks visibility before publication. It binds the exact request to a SHA-256 digest, validates evidence and uses compare-and-swap publication. The digest proves payload integrity. Learner consent comes from the explicit confirmation that the Tutor obtained before creating the owner-attributed Issue. The worker has no access to that confirmation in the conversation.

Jobs use pinned action revisions and hash-locked Python packages. The scheduled job uses contents write access. The issue worker also writes the result comment. Logs include status, commit and counts. Private Issues and comments retain the request and result separately from the authoritative state.

Synchronization runs on an explicit request. It pins upstream, validates blob integrity and publishes approved data paths plus installation metadata on the content branch. It excludes executable code, workflows, policy, Tutor instructions and personal paths. Previously read commits remain available in the private copy. GitHub permissions are repository-wide. Prompt and key isolation depend on the bounded runtime route and actual Project behavior.

## Executed checks

- Local tests rejected non-owner and edited-issue events, wrong digest, changed save retry, stale revision, duplicate session ID, corrupted index, upstream traversal and symlink. Candidate sync excluded protected paths and unreviewed executable files.
- The private fixture published a validated save, verified the result, and returned its original receipt on exact retry. An explicit content-branch metadata sync preserved the state ref.
- Owner-scoped overview and receipt archives were checked for the expected files and archive integrity. The overview archive had mode 0600.

Branch protection and collaborator settings have not been qualified as a deployment baseline. No hosted corpus delta has exercised the content sync. Per-record deletion and erasure from Git history, clones, Issues and backups remain open. Keep genuine learner data out of this fixture.
