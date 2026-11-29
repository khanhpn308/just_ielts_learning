# Pagination and snapshot contract

Read in one STABLE PostgreSQL function call. The statement's MVCC snapshot covers live authorization, the owner revision, page boundary, exact count, metadata, and rows. The engine takes no owner revision lock for read-only requests. A concurrent uncommitted write is invisible. After commit, its owner revision and all related projections are visible together. The design does not pin a long-lived read transaction across pages. [PostgreSQL snapshots](https://www.postgresql.org/docs/17/transaction-iso.html) · [Function volatility](https://www.postgresql.org/docs/17/xfunc-volatility.html)

Sign canonical cursor body bytes with HMAC-SHA-256 using the privately stored installation key. The version is `p05-cursor-v1`. The MAC covers the version, binding digest, owner revision and last emitted ordering tuple. The digest binds the installation UUID, authenticated owner, operation, effective query filters and dates, timezone, sort and page size. The token uses canonical base64url encoding. It is opaque to the API client and signed rather than encrypted. Its ordering values are already exposed by the associated response. Treat it as private learning metadata. Each lab generates a fresh 32-byte key. A rotation invalidates cursors and forces a new first page. PostgreSQL uses a second keyed digest before comparing MACs. [PostgreSQL pgcrypto](https://www.postgresql.org/docs/17/pgcrypto.html)

Return `INVALID_CURSOR` for a mismatched scope, encoding, MAC, contract version or resolved relative date. Return `STALE_CURSOR` with `refresh_required:true` for a valid binding at a different owner revision. Fetch a first page after either rejection. A relative-date request can change scope at civil midnight and must restart. An explicit absolute range identifies the frozen historical period. Summary current due counts also bind the report's resolved current date.

| Operation | Order and unique tie-breaker |
| --- | --- |
| Due | Next due date ascending, exact entry key in C collation |
| First membership | Frozen introduction date ascending, entry key |
| Encounter/assessment activity and source links | Owner commit sequence ascending |
| Review history | Frozen date descending, event UUID ascending |
| Forgotten and recurring | Count descending, entry key or group UUID ascending |
| Open errors | Retest date ascending with unknown last, group UUID ascending |
| Error history and practice | Frozen date descending with unknown last, occurrence/attempt UUID ascending |
| Sessions | Saved session revision descending, session UUID ascending |
| Roadmap | Track key, ordered track/unit pair, or topic key |
| Progress | Bucket start ascending |

Fetch up to limit plus one rows internally and sign the final emitted row. Default due page is 10 and default ordinary page is 50. Page sizes 51–100 require both `large_page:true` and an operation grant permitting the override. Byte caps apply after field projection and count metadata. Lists and exact-key batches use 64 KiB, exact session summaries use 32 KiB, and profile/receipt use 16 KiB. If serialization would exceed the page budget, stop early with a continuation. If an exact request cannot fit or no whole row fits, fail with `BYTE_BUDGET_EXCEEDED`. The RPC uses UTF-8 byte length and reserves space for cursor and final metadata.
