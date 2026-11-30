#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <version>" >&2
  exit 1
fi

VERSION="v${1#v}"
SOURCE_SHA="${GITHUB_SHA:?}"
TAG_REF="refs/tags/${VERSION}"
git check-ref-format "$TAG_REF"

remote_tag_commit() {
  local refs
  refs=$(git ls-remote origin "$TAG_REF" "${TAG_REF}^{}") || return
  awk -v ref="$TAG_REF" '
    $2 == ref { tag = $1 }
    $2 == ref "^{}" { commit = $1 }
    END { print (commit == "" ? tag : commit) }
  ' <<< "$refs"
}

TAG_COMMIT=$(remote_tag_commit)
if [[ -n "$TAG_COMMIT" && "$TAG_COMMIT" != "$SOURCE_SHA" ]]; then
  echo "Release tag ${VERSION} points to ${TAG_COMMIT}, expected ${SOURCE_SHA}." >&2
  exit 1
fi

if IS_DRAFT=$(gh release view "$VERSION" --repo "$GITHUB_REPOSITORY" --json isDraft --jq .isDraft 2>/dev/null); then
  if [[ "$IS_DRAFT" != false || "$TAG_COMMIT" != "$SOURCE_SHA" ]]; then
    echo "Existing release ${VERSION} is unpublished or lacks the validated tag." >&2
    exit 1
  fi
  echo "Release ${VERSION} already exists at ${SOURCE_SHA}."
  exit 0
fi

RELEASE_NOTES=$(./.github/workflows/scripts/generate-release-notes.sh "$VERSION")
if [[ -z "$RELEASE_NOTES" ]]; then
  echo "No release notes for ${VERSION}." >&2
  exit 1
fi

gh release create "$VERSION" \
  --target "$SOURCE_SHA" \
  --title "$VERSION" \
  --notes "$RELEASE_NOTES" \
  --repo "$GITHUB_REPOSITORY"

if [[ "$(remote_tag_commit)" != "$SOURCE_SHA" ]]; then
  echo "Published release ${VERSION} does not have the validated tag." >&2
  exit 1
fi
