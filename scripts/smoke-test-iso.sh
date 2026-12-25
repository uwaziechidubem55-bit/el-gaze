#!/usr/bin/env bash
# Boot the live ISO in a disposable, headless QEMU VM and confirm LightDM starts.
set -Eeuo pipefail

ISO="${1:-}"
[[ -n "$ISO" && -s "$ISO" ]] || { echo "Usage: $0 path/to/el-gaze-amd64-unstable.iso" >&2; exit 2; }
command -v qemu-system-x86_64 >/dev/null || { echo 'qemu-system-x86_64 is required.' >&2; exit 2; }
command -v timeout >/dev/null || { echo 'coreutils timeout is required.' >&2; exit 2; }

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
LOG="${EL_GAZE_QEMU_LOG:-$ROOT/build/qemu-boot-smoke.log}"
BOOT_TIMEOUT="${EL_GAZE_QEMU_TIMEOUT:-360}"
mkdir -p "$(dirname -- "$LOG")"

CHECKSUM="${ISO}.sha256"
if [[ -s "$CHECKSUM" ]]; then
  (cd -- "$ROOT" && sha256sum --check --status "$CHECKSUM") || {
    echo 'ISO SHA-256 verification failed.' >&2
    exit 1
  }
else
  echo "No checksum sidecar found next to $ISO; proceeding without checksum verification." >&2
fi

ACCEL=( -accel tcg,thread=multi )
if [[ -c /dev/kvm && -r /dev/kvm && -w /dev/kvm ]]; then
  ACCEL=( -enable-kvm -cpu host )
fi

rm -f "$LOG"
timeout --signal=TERM --kill-after=10s "${BOOT_TIMEOUT}s" \
  qemu-system-x86_64 \
    "${ACCEL[@]}" \
    -m 4096 -smp 2 -vga std -display none -monitor none \
    -serial "file:$LOG" -no-reboot -boot order=d \
    -cdrom "$ISO" -net none \
    >"${LOG}.qemu-stderr" 2>&1 &
QEMU_PID=$!
cleanup() {
  kill "$QEMU_PID" 2>/dev/null || true
  wait "$QEMU_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

end=$((SECONDS + BOOT_TIMEOUT))
while (( SECONDS < end )); do
  if grep -Fq '=== END EL GAZE GRAPHICS DIAGNOSTICS ===' "$LOG" 2>/dev/null; then
    break
  fi
  if ! kill -0 "$QEMU_PID" 2>/dev/null; then
    break
  fi
  sleep 2
done

if ! grep -Fq '=== END EL GAZE GRAPHICS DIAGNOSTICS ===' "$LOG" 2>/dev/null; then
  echo "QEMU did not reach the EL gaze boot diagnostic marker within ${BOOT_TIMEOUT}s." >&2
  cat "${LOG}.qemu-stderr" >&2 || true
  tail -n 120 "$LOG" >&2 || true
  exit 1
fi
if ! grep -Eq 'ActiveState=active|ActiveState=activating' "$LOG"; then
  echo 'LightDM did not report active in the boot diagnostics.' >&2
  tail -n 160 "$LOG" >&2 || true
  exit 1
fi

echo 'QEMU live-ISO boot smoke test passed: boot diagnostics ran and LightDM was active.'
