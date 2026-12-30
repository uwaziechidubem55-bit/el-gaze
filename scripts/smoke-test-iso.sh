#!/usr/bin/env bash
# Boot the live ISO in a disposable, headless QEMU VM and confirm LightDM starts.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
ISO="${1:-}"
[[ -n "$ISO" ]] || { echo "Usage: $0 path/to/el-gaze-amd64-unstable.iso" >&2; exit 2; }
[[ "$ISO" == /* ]] || ISO="$ROOT/$ISO"
[[ -s "$ISO" ]] || { echo "ISO file is missing or empty: $ISO" >&2; exit 2; }
command -v qemu-system-x86_64 >/dev/null || { echo 'qemu-system-x86_64 is required.' >&2; exit 2; }
command -v timeout >/dev/null || { echo 'coreutils timeout is required.' >&2; exit 2; }

RUN_LOG_DIR="${RUNNER_TEMP:-${TMPDIR:-/tmp}}/el-gaze-qemu-${GITHUB_RUN_ID:-local-$$}"
LOG="${EL_GAZE_QEMU_LOG:-$RUN_LOG_DIR/qemu-boot-smoke.log}"
BOOT_TIMEOUT="${EL_GAZE_QEMU_TIMEOUT:-360}"
mkdir -p "$(dirname -- "$LOG")"
if ! : > "${LOG}.qemu-stderr"; then
  echo "Cannot create QEMU stderr log: ${LOG}.qemu-stderr" >&2
  exit 1
fi

CHECKSUM="${ISO}.sha256"
if [[ ! -s "$CHECKSUM" ]]; then
  echo "Required ISO SHA-256 sidecar is missing: $CHECKSUM" >&2
  exit 1
fi
# Compare digests, not the path embedded in sha256sum's sidecar. The ISO is
# built inside /workspace in Docker but checked on the GitHub runner host.
expected="$(awk 'NR == 1 {print $1; exit}' "$CHECKSUM")"
actual="$(sha256sum "$ISO" | awk '{print $1}')"
if [[ -z "$expected" || "$expected" != "$actual" ]]; then
  echo 'ISO SHA-256 verification failed.' >&2
  exit 1
fi

ACCEL=( -accel tcg,thread=multi )
if [[ -c /dev/kvm && -r /dev/kvm && -w /dev/kvm ]]; then
  ACCEL=( -enable-kvm -cpu host )
fi

rm -f "$LOG" "${LOG}.exit"
# Pre-create both files before launching the background job so a missing
# output directory fails immediately, rather than becoming a six-minute wait.
: > "$LOG"
: > "${LOG}.qemu-stderr"
QEMU_EXIT_FILE="${LOG}.exit"
QEMU_CHILD_PID_FILE="${LOG}.pid"
QEMU_MONITOR_SOCKET="${LOG}.monitor.sock"
SCREENSHOT="${LOG}.screen.png"
rm -f "$QEMU_MONITOR_SOCKET" "$SCREENSHOT"
(
  set +e
  timeout --signal=TERM --kill-after=10s "${BOOT_TIMEOUT}s" \
    qemu-system-x86_64 \
      "${ACCEL[@]}" \
      -m 4096 -smp 2 -vga std -display none \
      -monitor "unix:$QEMU_MONITOR_SOCKET,server=on,wait=off" \
      -serial "file:$LOG" -no-reboot -boot order=d \
      -cdrom "$ISO" -net none \
      >"${LOG}.qemu-stderr" 2>&1 &
  timeout_pid=$!
  printf '%s\n' "$timeout_pid" > "$QEMU_CHILD_PID_FILE"
  wait "$timeout_pid"
  qemu_status=$?
  printf '%s\n' "$qemu_status" > "$QEMU_EXIT_FILE"
  exit 0
) &
QEMU_PID=$!
cleanup() {
  if [[ ! -s "$QEMU_EXIT_FILE" && -s "$QEMU_CHILD_PID_FILE" ]]; then
    child_pid="$(cat "$QEMU_CHILD_PID_FILE")"
    kill "$child_pid" 2>/dev/null || true
  fi
  kill "$QEMU_PID" 2>/dev/null || true
  wait "$QEMU_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# In headless QEMU the Debian ISO's GRUB menu has no keyboard and can wait
# indefinitely for Enter. Let the menu appear, then select the default Live
# system entry through QEMU's local monitor.
for ((attempt = 0; attempt < 15; attempt++)); do
  [[ -S "$QEMU_MONITOR_SOCKET" ]] && break
  [[ -s "$QEMU_EXIT_FILE" ]] && break
  sleep 1
done
if [[ -S "$QEMU_MONITOR_SOCKET" && ! -s "$QEMU_EXIT_FILE" ]]; then
  sleep 5
  if ! python3 "$ROOT/scripts/qemu-monitor-command.py" "$QEMU_MONITOR_SOCKET" "sendkey ret"; then
    echo 'Warning: could not send Enter to the QEMU boot menu.' >&2
  fi
fi

end=$((SECONDS + BOOT_TIMEOUT))
screenshot_at=$((SECONDS + BOOT_TIMEOUT * 3 / 4))
screenshot_attempted=0
while (( SECONDS < end )); do
  if grep -Fq '=== END EL GAZE GRAPHICS DIAGNOSTICS ===' "$LOG" 2>/dev/null; then
    break
  fi
  if [[ -s "$QEMU_EXIT_FILE" ]] || ! kill -0 "$QEMU_PID" 2>/dev/null; then
    break
  fi
  if (( screenshot_attempted == 0 && SECONDS >= screenshot_at )); then
    screenshot_attempted=1
    python3 "$ROOT/scripts/qemu-screen-dump.py" "$QEMU_MONITOR_SOCKET" "$SCREENSHOT" || true
  fi
  sleep 2
done

if ! grep -Fq '=== END EL GAZE GRAPHICS DIAGNOSTICS ===' "$LOG" 2>/dev/null; then
  echo "QEMU did not reach the EL gaze boot diagnostic marker within ${BOOT_TIMEOUT}s." >&2
  if [[ -s "$QEMU_EXIT_FILE" ]]; then
    printf 'QEMU/timeout exit status: %s\n' "$(cat "$QEMU_EXIT_FILE")" >&2
  fi
  if [[ -s "$SCREENSHOT" ]]; then
    echo "QEMU display capture: $SCREENSHOT" >&2
  fi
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
