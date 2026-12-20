# EL gaze roadmap

This project is not yet a bootable operating system. Development is local and VM-first; no GitHub publish or real-disk install without the owner's explicit approval. Detailed acceptance gates: [`docs/os-completion-plan.md`](docs/os-completion-plan.md).

## Current phase — browser-shell prototype

- [x] Standalone branded desktop prototype with app registry, local-first search, wallpaper controls, Notepad, Writer/Sheets starters, and Calculator.
- [x] Vertical launcher and Notepad document tabs; document open/save/export paths and basic formula/search tests.
- [x] Product, architecture, licensing, safety, and design foundations.
- [ ] Owner-reserved issue: app-launcher/tabs fail to open in the owner's mobile preview; leave this for the owner to resolve before publishing.
- [ ] Verify the whole prototype in real mobile/desktop browsers and complete accessibility, keyboard/touch, and performance passes.

**Exit:** all prototype interactions verified in browsers, tests passing, prototype limitations clear. This does not mean the OS is complete.

## Phase 1 — scope, threat model, and platform decision

- [x] Owner direction: all OpenUltron and MasterPeon capabilities—including account/payment/selfie functions—are built-in OS features, not omitted or relegated to third-party downloads.
- [x] Pin current upstream head snapshots for audit and complete a selected-file static review of MasterPeon auth, chat routing, terminal/tool execution, deployment, and licenses; findings are in `docs/upstream-feature-inventory.md` (not approved build dependencies).
- [x] Define “EL” session activation and permission behavior, including Settings-based assistant/features, face/voice boundaries, voice-wide OS control, “EL sleep,” and the future native service contract, in `docs/session-activation-spec.md`.
- [x] Add Javis OS, Jarvis Desktop Voice Assistant, and AI-generated holograms as upstream feature candidates; link and README-level inventory is in `docs/upstream-feature-inventory.md`.
- [ ] Complete full source/API/dependency/license/security review and map every requested capability before importing code, including all three new repositories.
- [ ] Agree hardware, accessibility, localization, privacy, offline, minimum-spec, support, and release goals.
- [ ] Evaluate an Ubuntu LTS base at image-build time; current candidate to evaluate first is Ubuntu 26.04.1 LTS. Pin base image/package digests only after clean-VM build, update, and recovery tests.

## Phase 2 — reproducible native VM base

- [x] Add an experimental Debian Live x86-64 recipe and build command under `image/` and `scripts/build-vm-image.sh`; it stages the browser prototype in a standard XFCE desktop and does not auto-run it.
- [ ] Install/obtain live-build in a disposable Debian 13 amd64 build VM, produce and verify an image; QEMU/live-build are absent here and the current workspace is unprivileged, so the recipe has not been built or booted.
- [ ] Add signed base artifact verification, package provenance, SBOM, dependency/license/secrets scans, and clean-build reproducibility checks.
- [ ] Boot x86-64 UEFI image in disposable VMs; test snapshot/restore, failure recovery, and safe update rollback.
- [ ] Retain a standard/recovery desktop; do not modify host disks.

## Phase 3 — native desktop and standard apps

- [ ] Build a native Wayland-compatible shell/session with app launching, workspaces, accessibility, power, notifications, lock/logout/shutdown, and crash recovery.
- [ ] Integrate browser, file manager, text editor, office suite (DOCX/XLSX interoperability), calculator, calendar/clock, archive, screenshot, media viewer, accessibility, help, app center, and updater.
- [ ] Define user-data backup/restore, migration, quotas, file formats, autosave, and uninstall semantics.

## Phase 4 — security, privacy, and integrations

- [ ] Enforce permissions at OS level; add visible microphone/camera/screen/network/automation activity and a global stop control.
- [ ] Keep assistant and automation disabled by default; require user confirmation for consequential actions.
- [ ] Audit and port only approved OpenUltron functions through a mock-tested adapter.
- [ ] Add only separately approved, isolated, authorized Master-peon lab functions; do not ship unsafe or unbounded capabilities.
- [ ] Complete threat model, independent privacy/security review, and permission-revocation tests.

## Phase 5 — installer, updates, recovery, and device validation

- [ ] Implement a signed, non-destructive-by-default installer only after VM and recovery gates pass.
- [ ] Test install/update interruption, signature verification, rollback, failed boot, rescue media, reset, encryption, and recovery.
- [ ] Validate Wi-Fi, Bluetooth, graphics, audio, sleep/resume, external displays, accessibility, and hardware on a declared test matrix.

## Phase 6 — release readiness

- [ ] Complete legal/third-party notices, privacy/support docs, reproducible signed images, checksums, SBOM, release notes, and known issues.
- [ ] Run release-candidate and independent review; owner explicitly approves the artifact and any public push/install action.
