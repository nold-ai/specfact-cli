## 1. Scope and baseline

- [x] 1.1 Create a separate worktree from pinned protected dev and link Core #747.
- [ ] 1.2 Validate this change with strict OpenSpec and native planning checks.
- [ ] 1.3 Record the separate same-owner frozen-file reservation. Establish the
  expanded two-case executable mapping, then retain both expected baseline
  pin failures on this PR before changing the freezes.

## 2. Frozen dev dependency and license classification

- [ ] 2.1 Regenerate both frozen files with only the docutils 0.23.1 and filelock 4.3.3 updates and
  verify the generated artifact hashes, frozen parity, and dependency trust.
- [ ] 2.2 Propose the exact dev-only license row supported by the installed wheel
  evidence. Preserve the 0.23 row and confirm runtime and module scope exclusions.
- [ ] 2.3 Verify the frozen license checks and audit on the candidate. Preserve
  the distinct docutils and filelock audit outcomes for the combined comparison.

## 3. Existing delivery and review path

- [ ] 3.1 Publish the single signed PR against dev using nonclosing `Refs #747`.
- [ ] 3.2 Verify the trusted frozen CI run identifies the selected wheel bytes.
  Treat absent or different evidence as incomplete. Request separate admission
  before any necessary changes to the hosted evidence surface.
- [ ] 3.3 Obtain independent formal license approval and read back required
  checks on the final exact comparison. Return the shared-file reservation.
