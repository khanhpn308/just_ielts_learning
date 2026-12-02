# Candidate installation and recovery

Use a new independently owned private repository for synthetic qualification. Keep the existing IELTS deployment active until the owner approves a cutover.

## One-time installation

1. Create an empty private GitHub repository under the learner's account. Use an approved commit from the learning repository.
2. From the development checkout, use CPython 3.12 and authenticate GitHub CLI as the owner before bootstrapping. Omit `--authorize-maintenance` unless the owner approved daily decay.

   ```bash
   python3 -m file_learning.install OWNER/PRIVATE_REPOSITORY \
     --source APPROVED_COMMIT --timezone Asia/Bangkok --authorize-maintenance
   ```

3. Copy [Project instructions](../../../agent-runtime/PROJECT.md) into the ChatGPT Project. Configure the installed repository and installation ID. Enable the owner-authorized connection for exact repository reads and opening Issues. Limit connected repository access to this installation.
4. Protect the default branch and workflow files from unreviewed edits. Restrict collaborators and app access. Where supported, block force pushes and deletion on installed refs while allowing expected-HEAD publication. Verify settings on the actual installation before introducing personal data.

The initial progress commit contains five small files. The default branch runs the reviewed worker, the content branch holds learning materials and the state branch holds progress. Bootstrap uses an atomic push and compares the three branch heads after installation. After an interrupted bootstrap, inspect provider refs and the installation ID before retrying. A populated target is rejected.

The authorized schedule uses the learner's IANA timezone at 00:15. GitHub may delay or omit scheduled runs. The worker checks eligible outstanding thresholds on the next invocation. [GitHub scheduling](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onschedule)

## Save, retry and recovery

- Start or resume a tracked session from Project. Read the five startup files at one state commit. Keep unsaved work in the conversation during study.
- Ask to save and inspect the editable observations and next step. After confirmation, the Tutor opens the authorized Issue and verifies the receipt and checkpoint at the publication commit.
- If the result is uncertain, look up the existing save ID at the state head before retrying. Use the exact IDs and approved digest. Changing the payload requires fresh confirmation. If a lock exists, resume that same session. A missing chat leaves unsaved contents unknown.
- In a new chat request `Tiếp tục học`. Read the saved checkpoint, active-session metadata and matching receipt. Date-specific due retrieval uses an explicit date. The compact overview states its own as-of date.
- A confirmed zero-work closure records metadata. A lost nonempty session requires recovery of available evidence in the same session before closure. There is no timeout-based abandonment.

## Backup and migration

Create a scoped backup of pinned private state with `python3 -m file_learning.export OWNER/PRIVATE_REPOSITORY learning /secure/path/backup.zip`. Other scopes are `overview` and `receipts`. The archive uses local owner-only permissions on POSIX systems.

For historical analysis, `python3 -m file_learning.migration /secure/path/authorized-export.json /secure/path/baseline.json` verifies and preserves a historical baseline. The synthetic qualification covers preserved IDs, receipts, unknown dates and a deliberate early-review difference. Publication of a real migration requires a separate owner decision.

Closing a GitHub Issue leaves its contents in the repository. Git history, clones and backups can retain old data. Scoped deletion needs a separate retention and recovery procedure. See [security and privacy](SECURITY.md).
