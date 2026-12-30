#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE_DIR="$ROOT/image/live"
OUT_DIR="$ROOT/build"

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
[[ "$(uname -s)" == Linux ]] || fail 'Build only on a Linux host (or a Linux VM).'
command -v lb >/dev/null || fail 'live-build is missing. Install it on a disposable Debian build VM, then retry.'
command -v dpkg >/dev/null || fail 'dpkg is required.'
[[ -s /usr/share/keyrings/debian-archive-keyring.gpg ]] || fail 'Install debian-archive-keyring on the build host, then retry.'
[[ "$(dpkg --print-architecture)" == amd64 ]] || fail 'This first reference image targets amd64; ARM64 is a later build target.'
[[ -f "$IMAGE_DIR/config/package-lists/el-gaze.list.chroot" ]] || fail 'Image config is incomplete.'
command -v cmake >/dev/null || fail 'Install cmake for the native Qt app.'
command -v c++ >/dev/null || fail 'Install a C++ compiler for the native Qt app.'
command -v pkg-config >/dev/null || fail 'Install pkg-config for the native Qt app.'
pkg-config --exists Qt6Widgets Qt6Network || fail 'Install Qt 6 development packages.'

if (( EUID != 0 )); then
  command -v sudo >/dev/null || fail 'Run as root or install sudo in the disposable build VM.'
  exec sudo -- "$ROOT/scripts/build-vm-image.sh" "$@"
fi

mkdir -p "$OUT_DIR"
WORK_DIR="${EL_GAZE_BUILD_WORKDIR:-$OUT_DIR/live-build}"
[[ "$WORK_DIR" == "$OUT_DIR"/* ]] || fail 'EL_GAZE_BUILD_WORKDIR must be inside the project build/ directory.'
mkdir -p "$WORK_DIR"

# Re-sync the checked-in prototype into the chroot overlay before each build.
rm -rf "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/apps" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/assets"
cp -a "$ROOT/apps" "$ROOT/assets" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/"
cp "$ROOT/README.md" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/README-prototype.md"
rm -rf "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/docs"
cp -a "$ROOT/docs" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/docs"
install -D -m 0644 "$ROOT/docs/el-gaze-help.md" "$IMAGE_DIR/config/includes.chroot/usr/share/doc/el-gaze/HELP.md"
rm -rf "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/services"
cp -a "$ROOT/services" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/services"
install -D -m 0755 "$ROOT/scripts/el-gaze" "$IMAGE_DIR/config/includes.chroot/usr/local/bin/el-gaze"
install -D -m 0755 "$ROOT/scripts/el-gaze-desktop" "$IMAGE_DIR/config/includes.chroot/usr/local/bin/el-gaze-desktop"
install -D -m 0755 "$ROOT/scripts/el-gaze-native-monitor" "$IMAGE_DIR/config/includes.chroot/usr/local/bin/el-gaze-native-monitor-launcher"
NATIVE_BUILD_DIR="$WORK_DIR/native-monitor-build"
rm -rf "$NATIVE_BUILD_DIR"
cmake -S "$ROOT/apps/native/asset-monitor" -B "$NATIVE_BUILD_DIR" -DCMAKE_BUILD_TYPE=Release
cmake --build "$NATIVE_BUILD_DIR" --parallel
DESTDIR="$IMAGE_DIR/config/includes.chroot" cmake --install "$NATIVE_BUILD_DIR" --prefix /usr/local --strip
install -D -m 0644 "$ROOT/image/live/config/includes.chroot/usr/share/applications/el-gaze-native-monitor.desktop" "$IMAGE_DIR/config/includes.chroot/usr/share/applications/el-gaze-native-monitor.desktop"
mkdir -p "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/scripts"
install -D -m 0644 "$ROOT/scripts/optional_apps.py" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/scripts/optional_apps.py"
install -D -m 0644 "$ROOT/scripts/desktop_apps.py" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/scripts/desktop_apps.py"
install -D -m 0644 "$ROOT/scripts/voice_recognition.py" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/scripts/voice_recognition.py"
install -D -m 0644 "$ROOT/scripts/network_settings.py" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/scripts/network_settings.py"
install -D -m 0644 "$ROOT/scripts/veracrypt_installer.py" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/scripts/veracrypt_installer.py"
install -D -m 0644 "$ROOT/scripts/ollama_runtime.py" "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/scripts/ollama_runtime.py"

# Bundle upstream sources and their license notices, excluding VCS history and generated dependencies/caches.
rm -rf "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/vendor"
mkdir -p "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/vendor"
tar -C "$ROOT/vendor" --exclude='*/.git' --exclude='*/.venv' --exclude='*/node_modules' --exclude='*/__pycache__' --exclude='*/.pytest_cache' --exclude='*/build' --exclude='*/dist' -cf - . | tar -C "$IMAGE_DIR/config/includes.chroot/opt/el-gaze/vendor" -xf -

# Install delayed diagnostics, and keep their output concise enough to survive CI log tailing.
DIAG_DIR="$IMAGE_DIR/config/includes.chroot/etc/systemd/system"
mkdir -p "$DIAG_DIR/timers.target.wants"

cat > "$DIAG_DIR/el-gaze-qemu-diagnostics.service" <<'DIAG_SERVICE'
[Unit]
Description=EL gaze QEMU graphical boot diagnostics

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'if [ ! -e /dev/ttyS0 ]; then exit 0; fi; { echo "=== EL GAZE GRAPHICS DIAGNOSTICS ==="; date; echo "=== LIGHTDM STATE ==="; systemctl show lightdm -p LoadState -p ActiveState -p SubState -p Result -p ExecMainStatus; systemctl --no-pager --full status lightdm; echo "=== LIGHTDM JOURNAL ==="; journalctl -b -u lightdm --no-pager -n 80; echo "=== LOGIND SEAT ==="; loginctl show-seat seat0; echo "=== DISPLAY DEVICES ==="; ls -la /dev/dri /tmp/.X11-unix 2>&1; echo "=== SESSION PROCESSES ==="; ps -eo pid,ppid,stat,comm,args | grep -E "(lightdm|xfce|Xsession|Xorg|Xwayland)" | grep -v grep || true; echo "=== XSESSION ERRORS ==="; for f in /home/elgaze/.xsession-errors /var/lib/lightdm/.xsession-errors; do if [ -f "$f" ]; then echo "--- $f ---"; tail -n 60 "$f"; fi; done; echo "=== XORG ERROR SUMMARY ==="; for f in /var/log/lightdm/x-0.log /var/log/Xorg.0.log; do if [ -f "$f" ]; then echo "--- $f ---"; grep -E "\\(EE\\)|\\(WW\\)|Fatal|Server terminated|modeset\\(0\\): (Output|Virtual|Using|Connected|No|failed)|Log file|kmsro" "$f" | tail -n 60 || true; fi; done; echo "=== LIGHTDM LOG TAIL ==="; if [ -f /var/log/lightdm/lightdm.log ]; then tail -n 60 /var/log/lightdm/lightdm.log; fi; echo "=== END EL GAZE GRAPHICS DIAGNOSTICS ==="; } > /dev/ttyS0 2>&1'
DIAG_SERVICE

cat > "$DIAG_DIR/el-gaze-qemu-diagnostics.timer" <<'DIAG_TIMER'
[Unit]
Description=Delayed EL gaze QEMU graphical boot diagnostics

[Timer]
OnBootSec=180s
Unit=el-gaze-qemu-diagnostics.service

[Install]
WantedBy=timers.target
DIAG_TIMER

ln -sfn ../el-gaze-qemu-diagnostics.timer \
  "$DIAG_DIR/timers.target.wants/el-gaze-qemu-diagnostics.timer"

cd "$WORK_DIR"
rm -rf "$WORK_DIR/config"
cp -a "$IMAGE_DIR/config" .
lb config \
  --ignore-system-defaults \
  --mode debian \
  --initramfs live-boot \
  --initsystem systemd \
  --distribution trixie \
  --architectures amd64 \
  --linux-packages linux-image \
  --linux-flavours amd64 \
  --mirror-bootstrap http://deb.debian.org/debian \
  --mirror-chroot http://deb.debian.org/debian \
  --mirror-binary http://deb.debian.org/debian \
  --mirror-chroot-security http://security.debian.org/debian-security \
  --mirror-binary-security http://security.debian.org/debian-security \
  --security false \
  --firmware-chroot false \
  --firmware-binary false \
  --binary-images iso-hybrid \
  --debian-installer live \
  --bootappend-live 'boot=live components username=elgaze hostname=el-gaze locales=en_US.UTF-8 keyboard-layouts=us console=tty0 console=ttyS0,115200n8 systemd.show_status=1' \
  --apt-recommends true
lb build

ISO="$WORK_DIR/live-image-amd64.hybrid.iso"
[[ -s "$ISO" ]] || fail "Build finished without expected ISO at $ISO"
install -m 0644 "$ISO" "$OUT_DIR/el-gaze-amd64-unstable.iso"
sha256sum "$OUT_DIR/el-gaze-amd64-unstable.iso" > "$OUT_DIR/el-gaze-amd64-unstable.iso.sha256"
printf '\nCreated an UNSTABLE VM image candidate (not release-ready):\n  %s\n  %s\n' \
  "$OUT_DIR/el-gaze-amd64-unstable.iso" "$OUT_DIR/el-gaze-amd64-unstable.iso.sha256"
printf 'Do not install on a real disk. Boot only in a disposable VM and test recovery first.\n'
