#!/usr/bin/env bash
# Builds the contract as an npm package (npm/package.json plus the compiled
# contract) and pushes it to a tag, so Brand Brain (LoRA-forge) installs it
# from git, without a registry:
#
#   "@silverside-ai/workflow-io-contract": "github:Silverside-AI/comfy-workflow-io-nodes#contract-v0.1.5"
#
# Usage, from the repo root, at the commit to package:
#
#   scripts/push_contract_package.sh <version> <label> <tag>
#
#   version  the package's version, e.g. 0.1.5 (pyproject.toml's)
#   label    what the contract's header names, e.g. v0.1.5 or alpha-<branch>
#   tag      the tag to push: contract-v<version> for a release, which is also
#            committed on the `contract` branch and never moved; anything else
#            (contract-alpha-<branch>) is replaced on each run.
#
# Needs python3, node (npx) and push access to origin. Doesn't touch the
# checkout or the index: the package is committed with git plumbing.
set -euo pipefail

VERSION=${1:?version}
LABEL=${2:?label}
TAG=${3:?tag}
BRANCH=contract
RELEASE=false
[ "$TAG" = "contract-v$VERSION" ] && RELEASE=true

if $RELEASE && git ls-remote --exit-code --tags origin "refs/tags/$TAG" >/dev/null; then
  echo "$TAG already exists on origin: nothing to do."
  exit 0
fi

PKG=$(mktemp -d)
INDEX=$(mktemp -u)
trap 'rm -rf "$PKG" "$INDEX"' EXIT

python3 scripts/generate_workflow_io_contract.py --release "$LABEL"
cp dist/workflow-io-contract.ts "$PKG/"
npx -y -p typescript@5 tsc "$PKG/workflow-io-contract.ts" \
  --declaration --module esnext --target es2020 --moduleResolution bundler \
  --strict --skipLibCheck --outDir "$PKG"
python3 - "$PKG/package.json" "$VERSION" <<'EOF'
import json, sys
path, version = sys.argv[1], sys.argv[2]
pkg = json.load(open("npm/package.json"))
pkg["version"] = version
with open(path, "w") as f:
    json.dump(pkg, f, indent="\t")
    f.write("\n")
EOF

SOURCE=$(git rev-parse HEAD)
GIT_DIR=$(git rev-parse --absolute-git-dir)
TREE=$(export GIT_DIR GIT_INDEX_FILE=$INDEX GIT_WORK_TREE=$PKG
  git -C "$PKG" add -A && git write-tree)
MESSAGE="workflow-io-contract $VERSION ($LABEL) from $SOURCE"

if $RELEASE; then
  # On top of the branch's last release, so the branch reads as the contract's history.
  PARENT=()
  if git fetch -q origin "refs/heads/$BRANCH" 2>/dev/null; then
    PARENT=(-p FETCH_HEAD)
  fi
  COMMIT=$(git commit-tree "$TREE" "${PARENT[@]}" -m "$MESSAGE")
  git push --atomic origin "$COMMIT:refs/heads/$BRANCH" "$COMMIT:refs/tags/$TAG"
else
  # An alpha: a commit only its tag points to, replaced on each run.
  COMMIT=$(git commit-tree "$TREE" -m "$MESSAGE")
  git push --force origin "$COMMIT:refs/tags/$TAG"
fi
echo "Pushed $TAG ($COMMIT)."
