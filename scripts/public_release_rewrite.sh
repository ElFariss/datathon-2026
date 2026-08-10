#!/usr/bin/env bash
set -euo pipefail

mode="${1:---dry-run}"
if [[ "$mode" != "--dry-run" && "$mode" != "--push" ]]; then
  echo "usage: $0 [--dry-run|--push]" >&2
  exit 2
fi

auth_header=""
if [[ "$mode" == "--push" ]]; then
  : "${GITHUB_TOKEN:?GITHUB_TOKEN is required for --push}"
  : "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY is required for --push}"
  auth_header="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$GITHUB_TOKEN" | base64 -w0)"
fi

command -v git-filter-repo >/dev/null || {
  echo "git-filter-repo is required" >&2
  exit 2
}

# Fetch every public-facing ref before changing anything. Capturing the exact
# old SHA lets the push phase use force-with-lease instead of a blind force.
if [[ "$mode" == "--push" ]]; then
  git -c http.https://github.com/.extraheader="$auth_header" fetch origin \
    '+refs/heads/*:refs/remotes/origin/*' --tags --force
else
  git fetch origin '+refs/heads/*:refs/remotes/origin/*' --tags --force
fi

git for-each-ref --format='%(refname:strip=3) %(objectname)' refs/remotes/origin/ \
  | grep -v '^HEAD ' > /tmp/public-release-before-branches.txt || true
git for-each-ref --format='%(refname:strip=2) %(objectname)' refs/tags/ \
  > /tmp/public-release-before-tags.txt || true

while read -r branch sha; do
  [[ -z "${branch:-}" ]] && continue
  git branch -f "$branch" "$sha"
done < /tmp/public-release-before-branches.txt

# The release branch contains the hardened .gitignore, scanner and SECURITY.md.
# Promote that exact tree to main before rewriting history so no cleanup work is
# lost when refs are replaced.
cleanup_tip="$(git rev-parse refs/remotes/origin/agent/public-release-cleanup)"
git branch -f main "$cleanup_tip"
git branch -f agent/public-release-cleanup "$cleanup_tip"

cat > /tmp/public-release-replacements.txt <<'EOF'
regex:(?i)Authorization\s*:\s*token\s+[0-9a-f]{16,}==>Authorization: token [REDACTED_REVOKED_CREDENTIAL]
regex:(?i)token\s*=\s*['\"][0-9a-f]{16,}['\"]==>REDACTED_SECRET_ASSIGNMENT
regex:(?i)(api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|password|passwd|token)\s*[:=]\s*['\"][^'\"\r\n]{16,}['\"]==>REDACTED_SECRET_ASSIGNMENT
regex:(?i)([?&]token=)[A-Za-z0-9._~-]{16,}==>token=[REDACTED_REVOKED_CREDENTIAL]
regex:https://x-access-token:\$\{GITHUB_TOKEN\}@github\.com/==>https://github.com/
regex:https://node[0-9]+-ai-hub\.ub\.ac\.id/user/[^/'\"\s]+/==>https://private-jupyter.invalid/user/redacted/
regex:node[0-9]+-ai-hub\.ub\.ac\.id/user/[^/'\"\s]+/==>private-jupyter.invalid/user/redacted/
regex:/home/[^/\s]+/<PROJECT_ROOT>==><PROJECT_ROOT>
regex:/home/[^/\s]+/adit/datathon-semi/==><PRIVATE_WORKSPACE>/
regex:nafisnaufal[0-9]+==><REDACTED_USER>
regex:<PROJECT_ROOT>==><PROJECT_ROOT>
EOF

# Remove the one-time bootstrap/import machinery entirely and redact private
# values everywhere else, including notebooks and generated manifests. The
# three provenance Parquet manifests below embed absolute source paths inside
# compressed binary metadata; their CSV equivalents remain in the repository.
git filter-repo --force \
  --replace-text /tmp/public-release-replacements.txt \
  --path .github/workflows/import-pasarpulse.yml \
  --path .github/workflows/bootstrap-pasarpulse.yml \
  --path .import-pasarpulse-trigger \
  --path .github/workflows/public-release-preflight.yml \
  --path .github/workflows/public-release-rewrite.yml \
  --path data/processed/pihps_revision_audit.parquet \
  --path data/processed/pihps_snapshot_manifest.parquet \
  --path data/processed/sp2kp_resource_manifest.parquet \
  --invert-paths

python scripts/public_release_scan.py --history
git fsck --full

# Ensure the expected release files survive the rewrite.
test -s SECURITY.md
test -s scripts/public_release_scan.py
test -s .gitignore

git for-each-ref --format='%(refname:strip=2) %(objectname)' refs/heads/ \
  > /tmp/public-release-after-branches.txt

echo "History rewrite validation passed for $(wc -l < /tmp/public-release-after-branches.txt) branches."

if [[ "$mode" == "--dry-run" ]]; then
  echo "Dry run complete. No remote refs were changed."
  exit 0
fi

# git-filter-repo deliberately removes origin. Restore a credential-free URL
# and authenticate pushes through the ephemeral HTTP header created above.
git remote add origin "https://github.com/${GITHUB_REPOSITORY}.git"

while read -r branch old_sha; do
  [[ -z "${branch:-}" ]] && continue
  new_sha="$(git rev-parse "refs/heads/$branch")"
  git -c http.https://github.com/.extraheader="$auth_header" push origin \
    "$new_sha:refs/heads/$branch" \
    "--force-with-lease=refs/heads/$branch:$old_sha"
done < /tmp/public-release-before-branches.txt

while read -r tag old_sha; do
  [[ -z "${tag:-}" ]] && continue
  if git show-ref --verify --quiet "refs/tags/$tag"; then
    new_sha="$(git rev-parse "refs/tags/$tag")"
    git -c http.https://github.com/.extraheader="$auth_header" push origin \
      "$new_sha:refs/tags/$tag" \
      "--force-with-lease=refs/tags/$tag:$old_sha"
  fi
done < /tmp/public-release-before-tags.txt

unset auth_header

echo "Sanitized history pushed with force-with-lease. Repository visibility was not changed."
