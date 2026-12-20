# EL gaze

**A 7th-generation computer experience — repo-ready prototype, not yet a replacement operating system.**

EL gaze is planned as a Linux-based, x86-64 desktop distribution with an AI-first shell. Its first milestone is a safe virtual-machine prototype; it will not modify or replace the host computer's operating system during development.

## Product intent

- Make OpenUltron's **assistant** capability the system's primary AI entry point.
- Include all capabilities from OpenUltron and MasterPeon as built-in EL gaze OS features, following source/license/platform review—including assistant, PC-control, security-lab, communications, account/payment, and selfie-based functions. The owner additionally requested consent-based local face recognition/verification; the reviewed OpenUltron docs describe Voice ID, not face recognition. Face/voice cues cannot reliably establish whether someone is lying, so EL gaze will not present a lie verdict or score. Sensitive features are available in the OS but require explicit opt-in, permissions, and safe isolation; identify any licensing/platform blocker rather than silently omitting functionality.
- Offer a future-facing desktop: voice-first and keyboard/pointer-accessible interaction, local-first privacy controls, modular workspaces, and explicit permission boundaries.
- Keep experimental features isolated and reversible.

## Current status

The repo contains a working, standalone **desktop-shell prototype** at `apps/shell/index.html`, plus the planning and safety foundation. The prototype runs locally in a modern browser and includes a clean wallpaper desktop with a centered original logo, icon-only taskbar, vertically tabbed Horizon App Shelf, Horizon Align visual startup, local wallpaper selection, local Gaze Search plus a DuckDuckGo web-search handoff, multi-document EL Notepad, EL Writer and EL Sheets starter editors, Calculator, and clearly marked planned native apps. It is **not** a bootable OS, installer, or real Linux desktop session yet, and it does not contain copied third-party source code. OpenUltron's public README describes a Windows 10/11 application, so Linux compatibility must be assessed before integration. MasterPeon describes a Kali/Docker penetration-testing platform; its testing tools must remain restricted to authorized lab use.

## Development path

1. Confirm a Linux base and run the first shell in a VM.
2. Audit source trees, dependency licenses, platform assumptions, and feature boundaries for both projects.
3. Build the EL gaze desktop shell and settings/permission model.
4. Port all OpenUltron capabilities as built-in EL gaze features, including voice, assistant, approved PC control, channels, and integrations; preserve notices and document any platform-specific implementation.
5. Integrate all MasterPeon capabilities as built-in features, including account/payment/selfie flows and the Security Lab; isolate execution tools, gate sensitive actions, and document licensing/platform blockers rather than silently dropping functions.
6. Test VM snapshots, upgrades, rollback, privacy, accessibility, and hardware support.
7. Only after those gates: produce a signed, documented install image and a recovery path. Never install over a user's current OS without an explicit, informed choice and a tested backup.

## Repo layout

- `apps/shell/index.html` standalone EL gaze desktop-shell prototype
- `docs/` product, architecture, security, licensing, app-platform, and milestone decisions
- `integrations/openultron/` adapter or port (future; pending audit)
- `integrations/masterpeon/` built-in Security Lab integration (future; pending audit)
- `call` executable entry point: `call EL` requests activation from the future native session service; it currently fails closed because the native service is not implemented
- `images/` reproducible VM/installer image definitions (future)
- `tests/` prototype smoke tests (growing into integration, VM, and safety tests)

## Upstream references

- OpenUltron: https://github.com/codeWithNitish01/OpenUltron
- Master-peon: https://github.com/uwaziechidubem55-bit/Master-peon

Do not assume upstream code is included merely because it is referenced here. Preserve upstream license files and notices if code is later incorporated. See `docs/licensing.md`.
