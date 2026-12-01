## Trust and rollback

The historical registry snapshot remains the immutable source for existing releases. Extend the packaged inventory with three records that pin the archive digest, installed-tree digest, and exact Modules candidate commit. The official catalog overlays these records so default upgrades and explicit installs use the same release identities. All existing installer and cache verification paths continue to use the packaged inventory. A local mirror can supply the same exact bytes.

The paired Modules PR holds the signed payloads in a review-only location. Review Modules first and retain the commit referenced by Core. Admit an additional release only through a reviewed inventory change. A release must have a passing v2 signature and matching digests before admission. Rejected keys can never grant another module version admission, even through rollback.

Core builds and verifies the wheel with read-only permissions. An explicit protected-main run can publish the tested distribution under the protected PyPI environment after review. Keep production gates off while the PRs are reviewed.
