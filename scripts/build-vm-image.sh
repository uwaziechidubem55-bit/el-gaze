#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE_DIR="$ROOT/image/live"
OUT_DIR="$ROOT/build"

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
[[ "$(uname -s)" == Linux ]] || fail 'Build only on a Linux host (or a Linux VM).'
command -v lb >/dev/null || fail 'live-build is missing. Install it on a disposable Debian build VM, then retry.'
command -v dpkg >/dev/null || fail 'dpkg is required.'
[[ "$(dpkg --print-architecture)" == amd64 ]] || fail 'This first reference image targets amd64; ARM64 is a later build target.'
[[ -f "$IMAGE_DIR/config/package-lists/el-gaze.list.chroot" ]] || fail 'Image config is incomplete.'

WORK_DIR="${EL_GAZE_BUILD_WORKDIR:-$HOME/el-gaze-live-build}"
[[ "$WORK_DIR" == /* && "$WORK_DIR" != "/" ]] || fail 'Build work directory must be an absolute, non-root path.'
case "$WORK_DIR" in
  "$ROOT"|"$ROOT"/*) fail 'Build work directory must be outside /workspaces.' ;;
esac

if (( EUID != 0 )); then
  command -v sudo >/dev/null || fail 'Run as root or install sudo in the disposable build VM.'
  exec sudo -- env EL_GAZE_BUILD_WORKDIR="$WORK_DIR" "$ROOT/scripts/build-vm-image.sh" "$@"
fi

mkdir -p "$OUT_DIR" "$WORK_DIR"

# Re-sync the checked-in prototype into the chroot overlay before each build.
rm -rf "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/apps" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/assets"
cp -a "$ROOT/apps" "$ROOT/assets" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/"
cp "$ROOT/README.md" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/README-prototype.md"

cd "$WORK_DIR"
rm -rf "$WORK_DIR/config"
cp -a "$IMAGE_DIR/config" .
lb config \
  --mode debian \
  --distribution trixie \
  --mirror-bootstrap https://deb.debian.org/debian \
  --mirror-chroot https://deb.debian.org/debian \
  --mirror-binary https://deb.debian.org/debian \
  --security false \
  --firmware-chroot false \
  --firmware-binary false \
  --architectures amd64 \
  --binary-images iso-hybrid \
  --debian-installer live \
  --bootappend-live 'boot=live components username=elgaze hostname=el-gaze locales=en_US.UTF-8 keyboard-layouts=us' \
  --apt-recommends true
lb build

ISO="$WORK_DIR/live-image-amd64.hybrid.iso"
[[ -s "$ISO" ]] || fail "Build finished without expected ISO at $ISO"
install -m 0644 "$ISO" "$OUT_DIR/el-gaze-amd64-unstable.iso"
sha256sum "$OUT_DIR/el-gaze-amd64-unstable.iso" > "$OUT_DIR/el-gaze-amd64-unstable.iso.sha256"
printf '\nCreated an UNSTABLE VM image candidate (not release-ready):\n  %s\n  %s\n' \
  "$OUT_DIR/el-gaze-amd64-unstable.iso" "$OUT_DIR/el-gaze-amd64-unstable.iso.sha256"
printf 'Do not install on a real disk. Boot only in a disposable VM and test recovery first.\n'
