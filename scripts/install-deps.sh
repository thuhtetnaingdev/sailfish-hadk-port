#!/usr/bin/env bash
# Host packages for the HADK Android 16 build on ubuntu-24.04.
set -euo pipefail

APT_OPTS=(-o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 -o Acquire::Retries=3)
apt_retry() {
  local attempt
  for attempt in 1 2 3; do
    if timeout 300 sudo apt-get "${APT_OPTS[@]}" "$@"; then return 0; fi
    echo "apt-get $* failed or timed out (attempt $attempt/3)" >&2
    sleep $((attempt * 10))
  done
  return 1
}
apt_retry update -qq
apt_retry install -y -qq --no-install-recommends \
  bc bison build-essential ccache cpio curl flex g++-multilib gcc-multilib git git-lfs gnupg gperf \
  imagemagick protobuf-compiler python3-protobuf lib32readline-dev lib32z1-dev libdw-dev \
  libelf-dev lz4 libncurses-dev libsdl1.2-dev libssl-dev libxml2 libxml2-utils lzop pngcrush rsync \
  schedtool squashfs-tools xsltproc zip zlib1g-dev python3 python-is-python3 perl patch unzip \
  btrfs-progs zstd openjdk-21-jdk-headless p7zip-full
sudo apt-get clean

git lfs install --skip-repo
git config --global user.name "Sailfish frogger CI"
git config --global user.email "ci@frogger.local"
git config --global color.ui false

mkdir -p "$HOME/bin"
curl -fsSL https://storage.googleapis.com/git-repo-downloads/repo -o "$HOME/bin/repo"
chmod +x "$HOME/bin/repo"
echo "$HOME/bin" >> "$GITHUB_PATH"
