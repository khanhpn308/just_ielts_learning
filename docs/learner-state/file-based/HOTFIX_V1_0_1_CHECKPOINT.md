# JUST IELTS — v1.0.1 hotfix deployment checkpoint

Date: 2026-12-07 ICT

Status: PATCH_DEPLOYED_MAIN; live initialization pending; release tag not created.

- Baseline release checkpoint: 7acd8fad3ff96dde1c55144aa6b7c3f666d9f2f5
- Development candidate: 826141cfcb9182e0a02666b82429f7b4df8440a6
- Development CI 47761610300: SUCCESS; 116 tests discovered, 115 passed, one expected F10 fixture skip, zero failures.
- Production template main: b680dce0352fcc5a1db8ffacbe0cf247d004f2f7
- Production CI 47761898129: SUCCESS
- Personal repository khanhpn308/just-ielts-personal main: bd7cc743a1465de75960ef4e4174e702da10d559
- Production and personal trees match: ae03188e95c9f91a6ac74dc9481fb422f4608acb
- Production 156 files, no progress/, learner-config/, library/private/; main only, zero Issues.
- Manifest digest: fad24d1e8dbb4baa87c3e18ec092d638a89078d9a58b16c8bd9913c2b958a4bf
- DEF-04: explicit personal repository binding; both direct forks and template-generated copies supported in tutor contracts.
- DEF-05: canonical source_commit specified and verified against personal tree; HTTP 422 for missing canonical commit classified as TEMPLATE_SOURCE_COMMIT_INVALID before initialization; provider read errors preserve uncertain-publication semantics.
- Tests added: wrong local source SHA, same-path different-byte tree mismatch, correct canonical source initialization, HTTP 422 classification and mutation uncertainty, contract compatibility.
- Personal Issue #1 remains open and unmodified; original run 47759072461 failed with GITHUB_UNCERTAIN. Neither learning branch exists. No learning data written, no retry submitted.
- Next: with learner authorization retry immutable Issue #1 once under patched runtime; verify definitive rejection and absent branches, then authorize corrected initialization using canonical main b680dce0352fcc5a1db8ffacbe0cf247d004f2f7. Verify initialized branches and installation ID before tracked learning.
- GitHub connector cannot create a release tag with available operations. v1.0.0 tag remains unchanged; formal v1.0.1 tag/release and live initialization/save E2E remain pending. Previous qualification limitations remain unchanged.
