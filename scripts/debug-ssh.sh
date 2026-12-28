#!/usr/bin/env bash
# Open an interactive tmate shell on the failed CI runner and publish its
# connection details as a release asset so the run owner can attach without
# reading live job logs. Only SSH keys on the workflow actor's GitHub profile
# are accepted by tmate.
set -euo pipefail
: "${GITHUB_ACTOR:?}" "${GITHUB_RUN_ID:?}" "${GH_TOKEN:?}" "${GH_REPO:?}"

TMATE_VERSION=2.4.0
tmate_dir=/tmp/frogger-tmate
mkdir -p "$tmate_dir"
TMATE="$tmate_dir/tmate"
if [[ ! -x $TMATE ]]; then
  archive=/tmp/tmate-static.tar.xz
  curl -fsSL --retry 3 -o "$archive" \
    "https://github.com/tmate-io/tmate/releases/download/${TMATE_VERSION}/tmate-${TMATE_VERSION}-static-linux-amd64.tar.xz"
  tar -xJf "$archive" -C "$tmate_dir" --strip-components=1
  rm -f "$archive"
fi

# Same restriction as action-tmate with limit-access-to-actor: true.
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
export ACTOR="$GITHUB_ACTOR"
python3 - > "$HOME/.ssh/authorized_keys" <<'PY'
import json, os, urllib.request

actor = os.environ["ACTOR"]
req = urllib.request.Request(
    f"https://api.github.com/users/{actor}/keys",
    headers={
        "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "frogger-ci-debug",
    },
)
with urllib.request.urlopen(req, timeout=30) as response:
    keys = json.load(response)
if not keys:
    raise SystemExit(f"No public SSH keys registered with {actor}'s GitHub profile")
for key in keys:
    print(key["key"])
PY
chmod 600 "$HOME/.ssh/authorized_keys"
grep -c . "$HOME/.ssh/authorized_keys" | sed 's/^/authorized GitHub keys: /'

echo 'set +e' > /tmp/tmate.bashrc
SOCK=/tmp/frogger-tmate.sock
rm -f "$SOCK"
"$TMATE" -S "$SOCK" -a "$HOME/.ssh/authorized_keys" \
  set-option -g default-command 'bash --rcfile /tmp/tmate.bashrc' \; \
  new-session -d
"$TMATE" -S "$SOCK" wait tmate-ready

ssh_cmd=$("$TMATE" -S "$SOCK" display -p '#{tmate_ssh}')
web_url=$("$TMATE" -S "$SOCK" display -p '#{tmate_web}')
if [[ -z $ssh_cmd ]]; then
  echo "::error::tmate did not report an SSH connection string"
  exit 1
fi

publish_dir=/tmp/frogger-debug
mkdir -p "$publish_dir"
details="$publish_dir/debug-session.txt"
cat > "$details" <<EOF
run_id=$GITHUB_RUN_ID
job=$GITHUB_JOB
actor=$GITHUB_ACTOR
expires_epoch=$(( $(date +%s) + 3600 ))
ssh=$ssh_cmd
web=$web_url
EOF
chmod 600 "$details"

tag=ci-debug
if ! gh release view "$tag" --repo "$GH_REPO" >/dev/null 2>&1; then
  gh release create "$tag" --repo "$GH_REPO" --prerelease --target "$GITHUB_SHA" \
    --title "CI debug sessions" \
    --notes "Connection details for failed CI runs that enabled the debug session. Only SSH keys on the workflow actor's GitHub profile are accepted. The session ends when the job ends or after about 60 minutes."
fi
if [[ -f /build/evidence/hybris-hal.log ]]; then
  tail -n 600 /build/evidence/hybris-hal.log > "$publish_dir/failure-log.txt"
  gh release upload "$tag" "$publish_dir/failure-log.txt" --repo "$GH_REPO" --clobber || true
fi
gh release upload "$tag" "$details" --repo "$GH_REPO" --clobber
echo "::notice::Debug SSH details are available to the run owner in the ci-debug release asset debug-session.txt"

# Keep the runner (and its synced source tree) alive while tmate is running.
deadline=$(( $(date +%s) + 3600 ))
while (( $(date +%s) < deadline )); do
  if [[ -f /continue ]] || ! pgrep -f "$TMATE" >/dev/null 2>&1; then
    break
  fi
  sleep 5
done
