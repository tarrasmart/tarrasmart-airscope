Release checklist — v0.1.0

Before publishing the repository publicly, complete the items below.

- [ ] Final code review: ensure no debug/test-only code remains.
- [ ] Run full secret-scan and fix any findings (truffleHog, git-secrets).
- [ ] Audit git history for accidental secrets; rotate any leaked credentials.
- [ ] Ensure `.gitignore` excludes runtime artifacts (DBs, exports).
- [ ] Confirm `LICENSE` is present and correct (MIT).
- [ ] Add `SECURITY.md` (done) and `CODE_OF_CONDUCT.md` (present).
- [ ] Ensure `README.md` clearly states demo vs production usage and PII guidance.
- [ ] Add CI gates: tests, bandit, secret-scan (done)
- [ ] Run dependency license check and record any non-compatible deps.
- [ ] Verify Dockerfiles and CI do not contain secrets.
- [ ] Add basic tests and smoke tests (tests added for export)
- [ ] Create release tag (v0.1.0) and draft release notes (CHANGELOG.md)
- [ ] Sanitize example config files (.env.sample) and remove any real endpoints/keys.
- [ ] Decide repository owner/contact and set `SECURITY_CONTACT` in `SECURITY.md`.
- [ ] If using company/brand names, confirm permissions for public use.
- [ ] Publish release and monitor issues/PRs for the first 72 hours.

Optional post-release:
- Add more tests, CI performance checks, and a small demo runner.
