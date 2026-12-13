#!/usr/bin/env bash
# Ship a verified release to a dedicated directory on Tencent Cloud.
# First-time Caddy routing must be verified outside this script.
set -euo pipefail

RELEASE_DIR="${1:-published/current}"
: "${TENCENT_SSH_HOST:?Set GitHub secret TENCENT_SSH_HOST}"
: "${TENCENT_SSH_USER:?Set GitHub secret TENCENT_SSH_USER}"
: "${TENCENT_DEPLOY_ROOT:?Set GitHub variable TENCENT_DEPLOY_ROOT}"

[[ "$TENCENT_SSH_HOST" =~ ^[a-zA-Z0-9.-]+$ ]] || exit 11
[[ "$TENCENT_SSH_USER" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 12
[[ "$TENCENT_DEPLOY_ROOT" =~ ^/srv/wafahome-[a-zA-Z0-9_-]+$ ]] || {
  echo "Refusing unsafe deployment root (require /srv/wafahome-*)" >&2; exit 13;
}
[[ -d "$RELEASE_DIR/public" ]] || exit 14
python3 deploy/check_release.py "$RELEASE_DIR"

version="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["site"]["version_number"])' "$RELEASE_DIR/release.json")"
digest="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha256"])' "$RELEASE_DIR/release.json")"
digest16="$(printf '%s' "$digest" | cut -c1-16)"
release="v$version-$digest16"
remote="$TENCENT_SSH_USER@$TENCENT_SSH_HOST"
root="$TENCENT_DEPLOY_ROOT"
export RSYNC_RSH="ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15"
ssh_opts=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15)

# .route-verified and current symlink are deliberate deployment blockers.
ssh "${ssh_opts[@]}" "$remote" \
  "test -f '$root/.route-verified' && test -L '$root/current' && test -d '$root/releases' && command -v rsync >/dev/null"
old="$(ssh "${ssh_opts[@]}" "$remote" "readlink '$root/current'")"
[[ "$old" =~ ^releases/v([0-9]+)-[a-f0-9]{16}$ ]] || {
  echo "Current target is not a versioned release; stop." >&2; exit 15;
}
previous_version="${BASH_REMATCH[1]}"
# Reject out-of-order publication events, never overwrite a same-version release.
if (( version < previous_version )); then
  echo "Refusing a downgrade from v$previous_version to v$version" >&2
  exit 16
fi
if (( version == previous_version )); then
  if [[ "$old" == "releases/$release" ]]; then
    echo "Release already active: $release"
    exit 0
  fi
  echo "Refusing a different payload for an existing Sites version" >&2
  exit 17
fi
ssh "${ssh_opts[@]}" "$remote" "test -d '$root/$old/public'" || {
  echo "Previous release cannot be restored; refusing activation" >&2
  exit 18
}

# Stage to an independent directory and check bytes on the remote host.
ssh "${ssh_opts[@]}" "$remote" \
  "test ! -e '$root/incoming/$release' && mkdir -p '$root/incoming/$release'"
rsync -a --delete "$RELEASE_DIR/" "$remote:$root/incoming/$release/"
ssh "${ssh_opts[@]}" "$remote" \
  "cd '$root/incoming/$release/public' && sha256sum -c ../SHA256SUMS >/dev/null && test ! -e '$root/releases/$release' && mv '$root/incoming/$release' '$root/releases/$release'"

switched=0
rollback() {
  if [[ "$switched" == 1 ]]; then
    echo "Post-publish check failed. Restoring previous version..." >&2
    ssh "${ssh_opts[@]}" "$remote" \
      "ln -s '$old' '$root/.rollback-$release' && mv -Tf '$root/.rollback-$release' '$root/current'"
  fi
}
trap rollback ERR

ssh "${ssh_opts[@]}" "$remote" \
  "ln -s 'releases/$release' '$root/.next-$release' && mv -Tf '$root/.next-$release' '$root/current'"
switched=1

# HTTP 200 alone is insufficient; compare bytes of a live static page.
expected="$(sha256sum "$RELEASE_DIR/public/en/about/index.html" | awk '{print $1}')"
actual="$(curl -fsSL --compressed --connect-timeout 12 --max-time 30 \
  -H 'Cache-Control: no-cache' "https://wafa.ltd/en/about/?release=$release" | sha256sum | awk '{print $1}')"
[[ "$expected" == "$actual" ]] || {
  echo "Live website differs from release; rolling back." >&2; false;
}

switched=0
trap - ERR
echo "Tencent site verified and activated: $release"
