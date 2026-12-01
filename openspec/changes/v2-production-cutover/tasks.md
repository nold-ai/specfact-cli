## 1. Prepare the worktree and scope

- [x] 1.1 Pin protected Core dev and create a linked cutover worktree.
- [x] 1.2 Define the paired admission, release, and rollback requirements.

## 2. Capture failing evidence

- [ ] 2.1 Write admission, catalog, and guarded publisher tests and capture the failing run.

## 3. Implement and verify

- [ ] 3.1 Pin the exact Modules artifact commit and preserve the historical trust checks.
- [ ] 3.2 Gate production release authority and remove the legacy credential paths.
- [ ] 3.3 Test the installed upgrade and rollback against the exact admitted payloads.
- [ ] 3.4 Run strict OpenSpec validation and the scoped review and quality gates.

## 4. Request review

- [ ] 4.1 Open the paired draft PRs and retain the immutable release evidence.
- [ ] 4.2 After reviewed merge, archive the completed change using OpenSpec and clean up its worktree.
