# Full study save and recovery — work in progress

Base: 5a0b184d0d6d14343a7e2da607153924c5901190. The prior synthetic continuation is preserved. This branch adds a candidate-only, owner-bound read adapter for existing P05 operations and the P06.6 Recovery class. The live-read service and native save path are not changed.

The hosted pilot's P05 read_permits currently grant only five operations. Before deploying this adapter, qualify and grant the existing owner only the additional read operations get_my_sessions, get_due_reviews, get_recent_vocabulary, get_open_errors, list_studied_items and get_learning_roadmap. No broad role or write grant is required. A first page is not a complete inventory.

Full study save is not yet implemented. Current approval insertion, pinned catalog and continuation worker are restricted to the original revision-2 item. Generalization requires verified observation capture, exact immutable multi-event plan, learner-bound consent and P065 authority checks in accordance with SESSION_END_SAVE_CONTRACT.md. Never broaden that revision-specific approval rule by simply removing its scope restriction. No E2E acceptance is claimed.
