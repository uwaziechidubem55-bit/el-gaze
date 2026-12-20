# EL gaze standard OS baseline

## Decision

Build EL gaze as a **Linux distribution layer**, not a new kernel or a web page pretending to be an OS. The first target is an x86-64 UEFI virtual machine. As of the current planning review, Ubuntu 26.04.1 LTS is the first candidate to evaluate; do not pin or ship it until its current support window, package set, update path, and recovery are validated at image-build kickoff. Use the standard Linux kernel, systemd, Wayland, PipeWire, XDG desktop/app conventions, and GNOME-compatible accessibility interfaces. Keep the custom EL gaze shell and app catalog as replaceable user-space components. Ubuntu's official 26.04 release notes list the LTS support commitment; see https://documentation.ubuntu.com/release-notes/26.04/.

This preserves ordinary PC compatibility and standard Linux tools while letting EL gaze develop a distinct desktop and app experience. It also means the first code being built is a **shell prototype**, not yet a bootable distribution.

## Why this baseline over other OS families

| Family | Strengths | Why it is not the EL gaze base |
| --- | --- | --- |
| Windows | Very broad PC/game/app ecosystem; familiar to many people | Proprietary base; not practical to fork into an independently branded OS. OpenUltron currently targets Windows, so it needs a Linux port/adapter or isolated compatibility strategy. |
| macOS | Polished, coherent hardware/software experience | Tied to Apple hardware and proprietary platform; not a distributable general-PC base. |
| ChromeOS | Strong managed-device and browser-first model | Cloud/web-centered constraints and not the best foundation for an open, general-purpose PC distribution. |
| Android/iOS | Mature mobile security, touch UX, app ecosystems | Designed for phones/tablets; not a direct PC desktop base. Android is Linux-kernel-based but carries a different app/runtime model. |
| BSD/Unix | Mature, principled systems; useful server and specialist platforms | Smaller desktop driver/app ecosystem for a first general-PC target. |
| Linux distributions | Open components, broad PC hardware support, desktop and application standards, many upstream choices | Requires EL gaze to own integration, update, signing, support, and QA. |

This is a product/engineering choice, not a claim that one OS is best for everyone.

## First hardware/boot target

- x86-64 UEFI virtual machine first; no installation on a user's real disk.
- Virtio graphics, storage, and network in the VM; common laptop/desktop device support is a later hardware-validation phase.
- GPT partitioning and ext4 for the first image; encryption and recovery design before real-hardware install tests.
- Secure Boot signing, installer UX, firmware updates, sleep/resume, Wi-Fi, Bluetooth, audio, printers, and accessibility require dedicated QA gates before any public release.

## Distribution approach

1. Start from a maintained Ubuntu LTS image and standard package repositories.
2. Add a small EL gaze system package and shell session; do not fork the kernel.
3. Keep standard Linux desktop/session available as a recovery path.
4. Package future apps as signed, permission-declared modules (Flatpak is a candidate for ordinary desktop apps; system services need stricter review).
5. Build reproducible VM images and updates with rollback before attempting an installer.
6. Preserve upstream licenses, security updates, and notices; maintain a third-party inventory.

## Current gap

The existing HTML shell is a product prototype and interaction test. It does not boot, manage processes, partition disks, install packages, operate hardware, or provide the Linux permission broker. Those require a real distribution build pipeline, native integration, VM tests, and eventual hardware tests. The prototype must not be used as an OS installer or represented as release-ready.
