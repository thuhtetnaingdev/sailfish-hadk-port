#!/usr/bin/env bash
# Start a detached tmate SSH session on a GitHub-hosted runner, restricted to
# the workflow actor's public GitHub SSH keys. Writes ssh-command and web-url
# outputs to $GITHUB_OUTPUT when set, and prints the SSH command to the log.
set -euo pipefail

log() { echo "[tmate] $*"; }

if ! command -v tmate >/dev/null 2>&1; then
    log "installing tmate"
    sudo apt-get update -qq
    sudo apt-get install -y -qq tmate
fi
log "tmate version: $(tmate -V 2>&1 | head -1 || true)"

mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
if [[ -n "${GITHUB_ACTOR:-}" ]]; then
    log "fetching public keys for actor $GITHUB_ACTOR"
    if ! curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 \
        -H "Authorization: Bearer ${GH_TOKEN:-}" \
        "https://api.github.com/users/${GITHUB_ACTOR}/keys" \
        | jq -r '.[].key' > "$HOME/.ssh/authorized_keys"; then
        echo "failed to fetch GitHub public keys for $GITHUB_ACTOR" >&2
        exit 1
    fi
    if [[ ! -s "$HOME/.ssh/authorized_keys" ]]; then
        echo "no public SSH keys found for $GITHUB_ACTOR" >&2
        exit 1
    fi
fi
log "authorized keys: $(wc -l < "$HOME/.ssh/authorized_keys")"

echo 'set +e' > "$HOME/.tmate.bashrc"
rm -f /tmp/tmate.sock
log "creating tmate session"
tmate -S /tmp/tmate.sock -a "$HOME/.ssh/authorized_keys" \
    set-option -g default-command "bash --rcfile $HOME/.tmate.bashrc" \; \
    new-session -d
log "waiting for tmate session to become ready"
if ! timeout 90 tmate -S /tmp/tmate.sock wait tmate-ready; then
    log "tmate did not become ready within 90s"
    tmate -S /tmp/tmate.sock display -p '#{tmate_ssh}' || true
    exit 1
fi
ssh_cmd=$(tmate -S /tmp/tmate.sock display -p '#{tmate_ssh}')
web_url=$(tmate -S /tmp/tmate.sock display -p '#{tmate_web}')
log "SSH: $ssh_cmd"
log "WEB: $web_url"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    {
        echo "ssh-command=$ssh_cmd"
        echo "ssh-address=${ssh_cmd#ssh }"
        echo "web-url=$web_url"
    } >> "$GITHUB_OUTPUT"
fi
