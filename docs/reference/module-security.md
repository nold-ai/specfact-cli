---
layout: default
title: Module Security
permalink: /reference/module-security/
description: Trust model, checksum and signature verification, and integrity lifecycle for module packages.
---

Module packages carry **publisher** and **integrity** metadata so installation, bootstrap, and runtime discovery verify trust before enabling a module.

> Modules docs handoff: this page remains in the core docs set as release-line overview content.
> Canonical bundle-specific deep guidance now lives in the canonical modules docs site, currently
> published at `https://modules.specfact.io/`.

## Trust model

- **Manifest metadata**: `module-package.yaml` may include `publisher` (name, email, attributes) and `integrity` (checksum, optional signature).
- **Checksum verification**: Verification computes a deterministic hash of the full module payload (all module files, with manifest canonicalization that excludes `integrity` itself). Supported algorithms: `sha256`, `sha384`, `sha512` in `algo:hex` format.
- **Signature verification**: If `integrity.signature` is present and a public key is configured, signature validation proves provenance over the same full payload.
- **Publisher trust gate**: Non-official publishers require one-time explicit trust (interactive confirmation or `--trust-non-official` / `SPECFACT_TRUST_NON_OFFICIAL`).
- **Denylist gate**: Modules listed in denylist are blocked before install/bootstrap regardless of source.

## Workspace command authority

Default grouped registration rejects category-less project modules before registration or import effects.
Permanent `init`, `module` and `upgrade` commands require resolved built-in package paths in both modes.
Unverified workspace packages cannot supply the official `project`, `backlog`, `code`, `spec`, `govern` or
`requirements` roots. Supported official bundles installed with `--scope project` retain their canonical roots
only after complete filesystem checksum and signature verification, including untracked module source files,
against the public key bundled with the CLI and matching
signed official bundle metadata. Payload symlink members, standalone bytecode, uncovered executable source and missing keys fail closed.
Current-interpreter source caches remain compatible only when their compiled bytes match the signed source.
Verification compares those bytes without executing or deserializing candidate caches. Unsigned/test flags, installation receipts and
`SPECFACT_MODULE_PUBLIC_KEY_PEM` overrides cannot grant these project root commands.

Categorized project packages can populate shared category-member loaders even when their commands do not name a
root. They therefore require authenticated official bundle authority before candidate selection and registration.
The same gate covers category mounts induced by explicit bundle metadata or namespaced bundle aliases.
Explicit legacy registration retains unreserved category-less project commands without an official mount claim;
non-project categorized routing retains its existing policy. These controls protect command admission and import activation, and do not sandbox intentionally
invoked module code.

## Preparing project-scoped release artifacts

Publish regular payload files rather than symlinks. Replace links with their intended files before signing;
remove standalone bytecode and executable files under directories excluded from signing. Regenerate ordinary
source caches with the target interpreter, or remove stale or transformed caches before project installation.
The strict project-root admission check independently verifies these conditions. Passing a companion repository
signing or release-verification command alone does not establish eligibility for privileged project roots.

## Integrity flow

1. Discovery reads `module-package.yaml` and parses `integrity.checksum`.
2. At install/bootstrap/verification time, the tool hashes the full module payload and compares it to `integrity.checksum`.
3. On mismatch, the module is skipped and a security warning is logged.
4. Other modules continue to register; one failing trust does not block the rest.

## Signing automation

- **Script**: `scripts/sign-module.sh` signs one or more `module-package.yaml` manifests.
- **Payload scope**: Signing covers all files under the module directory (not only the manifest).
- **Encrypted key support**: Passphrase can be provided with:
  - `--passphrase` (local only; avoid shell history in CI)
  - `--passphrase-stdin` (recommended for secure piping)
  - `SPECFACT_MODULE_PRIVATE_SIGN_KEY_PASSPHRASE`
- **Key sources**:
  - `--key-file`
  - `SPECFACT_MODULE_PRIVATE_SIGN_KEY` (PEM content)
  - `SPECFACT_MODULE_PRIVATE_SIGN_KEY_FILE`
- **Version guard**: Changed module contents must have a bumped module version before signing. Override exists only for controlled local cases via `--allow-same-version`.
- **Changed-only release mode**: `scripts/sign-modules.py --changed-only --base-ref <git-ref> --bump-version <patch|minor|major>` auto-selects modules with payload changes, bumps versions when unchanged, and signs only those modules.
- **Version decoupling**: module versions are semver-managed per module payload and do not need to track CLI package version.
- **CI secrets**:
  - `SPECFACT_MODULE_PRIVATE_SIGN_KEY`
  - `SPECFACT_MODULE_PRIVATE_SIGN_KEY_PASSPHRASE`
- **Verification command** (`verify-modules-signature.py`). Use the canonical
  flags in `scripts/module-verify-policy.sh`. The PR orchestrator checks module
  signatures and version discipline on pull requests and protected branches.
- **Pre-commit**. For staged module changes, `scripts/pre-commit-verify-modules.sh`
  selects the strict policy on `main` and the PR policy elsewhere.

## Official module releases after key rotation

The replacement public key is packaged with Core at
`src/specfact_cli/registry/module-signing-public-next.pem`. The retired key cannot
verify a new release. Existing approved versions remain available by their exact
published archive and installed-tree digests.

The first reviewed cutover adds Project 0.41.34, Code Review 0.51.4, and Codebase
0.42.4. The official catalog and installer resolve those archives at the pinned
Modules revision. Install a historical version explicitly to roll back. For
example:

```bash
specfact module install nold-ai/specfact-project --version 0.41.27 --reinstall
```

Production publishing requires a reviewed protected-main dispatch and an enabled
publication gate. The coordinated release procedures live in the publishing
and release workflows.

## Versioned dependencies

Manifest may declare versioned module and pip dependencies via `module_dependencies_versioned` and `pip_dependencies_versioned` (each entry: `name`, `version_specifier`). These are parsed and stored for installation-time resolution while keeping legacy `module_dependencies` / `pip_dependencies` lists backward compatible.

Privileged project-root admission binds discovery fields to the same normalized manifest captured in the signed
payload. It also completes reproduction of any permitted source caches before checking a fresh executable inventory.
The final check compares membership, source/native digests and raw cache bodies without executing candidate code or
invoking compilation. Admission and its recheck precede schema, bridge, protocol and import-root registration effects.
These checks authenticate the admission snapshot; they do not make a mutable workspace immutable after admission.
