---
layout: default
title: Publishing Modules
permalink: /guides/publishing-modules/
description: Package and publish SpecFact modules to a registry (tarball, checksum, optional signing).
---

This guide describes how to package a SpecFact module for registry publishing: validate structure, create a tarball and checksum, optionally sign the manifest, and automate publishing in the dedicated modules repository.

> Modules docs handoff: this page remains in the core docs set as release-line overview content.
> Canonical bundle-specific deep guidance now lives in the canonical modules docs site, currently
> published at `https://modules.specfact.io/`.

## Repository ownership

- `specfact-cli` owns the lean runtime, bundled modules under `src/specfact_cli/modules/`, shared contracts, and CI that verifies those bundles.
- `specfact-cli-modules` owns official workflow bundle payloads, the **marketplace** `registry/index.json`, and publish automation for bundles shipped from that repo.

If you are publishing an official marketplace bundle, work from `nold-ai/specfact-cli-modules`.

## Module structure

Your module must have:

- A directory containing `module-package.yaml` (the manifest).
- Manifest fields: `name`, `version`, `commands` (required). For marketplace distribution, use `namespace/name` (e.g. `acme-corp/backlog-pro`) and optional `publisher`, `tier`.

Recommended layout:

```text
<module-dir>/
  module-package.yaml
  src/
    __init__.py
    commands.py   # or app.py, etc.
```

Exclude from the package: `.git`, `__pycache__`, `tests`, `.pytest_cache`, `*.pyc`, `*.pyo`.

## Script: publish-module.py

Use `scripts/publish-module.py` to validate, package, and optionally sign a module.

```bash
# Basic: create tarball and SHA-256 checksum
python scripts/publish-module.py path/to/module -o dist

# Write a registry index fragment (for merging into your registry index)
python scripts/publish-module.py path/to/module -o dist \
  --index-fragment dist/entry.yaml \
  --download-base-url https://registry.example.com/packages/

# Sign the manifest after packaging (requires key)
python scripts/publish-module.py path/to/module -o dist --sign
python scripts/publish-module.py path/to/module -o dist --sign --key-file /path/to/private.pem
```

Options:

- `module_path`: Path to the module directory or to `module-package.yaml`.
- `-o` / `--output-dir`: Directory for `<name>-<version>.tar.gz` and `<name>-<version>.tar.gz.sha256`.
- `--sign`: Run `scripts/sign-modules.py` on the manifest (uses `SPECFACT_MODULE_PRIVATE_SIGN_KEY` or `--key-file`).
- `--key-file`: Path to PEM private key when using `--sign`.
- `--index-fragment`: Write a single-module index entry (id, latest_version, download_url, checksum_sha256) to the given path.
- `--download-base-url`: Base URL for `download_url` in the index fragment.

Namespace and marketplace: If the manifest has `publisher` or `tier`, the script requires `name` in `namespace/name` form and validates format (`^[a-z][a-z0-9-]*/[a-z][a-z0-9-]+$`).

## Signing for custom registries

Follow your registry's signing policy. To include a signature in the tarball, run
`scripts/sign-modules.py` before packaging.

- Set `SPECFACT_MODULE_PRIVATE_SIGN_KEY` for an inline PEM. For an encrypted key, also set
  `SPECFACT_MODULE_PRIVATE_SIGN_KEY_PASSPHRASE`. To use a key file, pass `--key-file` and,
  if needed, `--passphrase` or `--passphrase-stdin` to the signer.
- Bump the module version before signing changed content. See
  [Module signing and key rotation](module-signing-and-key-rotation.md).

## GitHub Actions workflow

Core owns bundled module assets. Its release dispatch requires protected `main`,
explicit publication consent, the production and module opt-in flags, and review
in the bundled module release environment. The Modules repository owns the
official marketplace index and its own protected publishing workflow.

## Release flow summary (bundled modules in specfact-cli)

1. Bump the bundled module `version` in `module-package.yaml` above the latest version in the bundled cutoff.
2. Obtain a V2 signature for the changed manifest through the approved signing process. Core's
   `sign-modules.yml` workflow verifies checked-in manifests and versions.
3. Verify the signed manifest and merge it to protected `main` through the usual pull request process.
4. After release review, manually run Core's `publish-modules.yml` from protected `main`. Supply
   `module_path` and set `publish_module` to `true`. The workflow requires
   `PRODUCTION_PUBLISH_ENABLED` and `MODULE_PUBLICATION_ENABLED` to be `true` and approval in
   the `bundled-module-release` environment.
5. Review the pull request for `resources/bundled-module-registry/index.json` if the workflow opens one.
   The workflow verifies the published asset before proposing the update.

For **marketplace** bundles, dispatch `publish-modules.yml` from protected `main` in
`specfact-cli-modules`. Follow that repository's publishing guide and registry pull request flow.
Its `module-signing` environment protects signing with the pinned V2 key.

## Best practices

- Bump module `version` in `module-package.yaml` whenever payload or manifest content changes; keep versions immutable for published artifacts.
- Use `namespace/name` for any module you publish to a registry.
- Before merging to a protected branch such as `main`, run strict verification (same bundle as
  `main` pre-commit and `sign-modules.yml` push verify), e.g. `hatch run verify-modules-signature` or
  `python scripts/verify-modules-signature.py` with the flags in `scripts/module-verify-policy.sh`
  (`VERIFY_MODULES_STRICT`). Local pre-commit outside `main` and pull requests targeting `dev`
  use the relaxed **`VERIFY_MODULES_PR`** bundle (`--skip-checksum-verification`). See
  [Module signing and key rotation](module-signing-and-key-rotation.md). Follow your registry’s policy if stricter.
- Prefer `--download-base-url` and `--index-fragment` when integrating with a custom registry index.

## See also

- [Module marketplace](../module-system/module-marketplace.md) – Discovery, trust, and security.
- [Module signing and key rotation](module-signing-and-key-rotation.md) – Keys, signing, and verification.
- [Custom registries](../module-system/custom-registries.md) – Adding and configuring registries for install/search.
