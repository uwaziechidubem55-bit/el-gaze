#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "$(uname -s)" != Linux ]] || ! command -v apt-get >/dev/null; then
  echo 'This bootstrap is only for a Debian/Ubuntu Linux build VM with apt.' >&2
  exit 1
fi
if [[ "$(id -u)" -eq 0 ]]; then
  SUDO=()
elif command -v sudo >/dev/null; then
  SUDO=(sudo)
else
  echo 'Need root or sudo inside the disposable build VM.' >&2
  exit 1
fi

cat <<'NOTICE'
This installs OS packages only in the machine where you run it.
Run it inside a disposable Debian 13 amd64 build VM, NOT on your everyday PC.
It does not install EL gaze or write an ISO to a disk.
NOTICE
read -r -p 'Type BUILD-VM to continue: ' answer
[[ "$answer" == BUILD-VM ]] || { echo 'Cancelled.'; exit 1; }

"${SUDO[@]}" apt-get update
"${SUDO[@]}" apt-get install -y --no-install-recommends \
  live-build debootstrap xorriso squashfs-tools dosfstools mtools \
  grub-pc-bin grub-efi-amd64-bin grub-efi-ia32-bin \
  qemu-system-x86 qemu-utils ovmf ca-certificates git

printf '\nBuild tools installed. Next: clone/copy EL gaze in this disposable VM and run ./scripts/build-vm-image.sh\n'
