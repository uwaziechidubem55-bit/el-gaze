# EL gaze OS completion plan

**Status:** planning and browser-shell prototype only. This document is the acceptance checklist for turning the prototype into a tested, installable Linux distribution. Nothing here claims a bootable OS exists. Development stays local and VM-first; no GitHub publish, real-disk installation, or upstream code import is authorized by this plan.

## Definition of done

EL gaze is ready for a public installable release only when it has all of the following, demonstrated in reproducible tests:

1. A pinned, supported Linux base and reproducible image build with an auditable software bill of materials (SBOM).
2. A native login session and shell that start from cold boot and remain usable if the EL gaze shell fails; standard recovery session available.
3. User applications launched as ordinary processes with least privilege; no browser page is presented as a full operating system.
4. Working, documented app installation/removal, signed update verification, rollback, backup, and recovery flows.
5. Security/privacy controls implemented in the OS—not only described in UI—including permission prompts, activity indicators, revocation, and a reliable stop mechanism.
6. Accessibility, compatibility, privacy, threat-model, and security tests passing on a declared hardware/VM matrix.
7. Third-party license, attribution, source-offer, and distribution obligations reviewed and complete.
8. An installer that names the target disk, clearly explains destructive effects, protects existing data by default, and requires explicit confirmation; tested recovery media and release instructions.
9. A signed, reproducible release artifact tested by someone other than its builder. No host-disk or production-device installation until this gate is met and the owner explicitly chooses it.

## Stage 0 — finish the browser prototype (current)

- [x] Minimal EL gaze desktop identity and clean centered-logo desktop.
- [x] Search handoff, Notes/Notepad, Writer/Sheets starter prototypes, Calculator, wallpaper selection, app catalog prototypes.
- [x] Basic smoke, search, and formula tests.
- [ ] Resolve app-launcher interaction bug on the actual Arena/mobile preview; this is deliberately left for the owner to handle before publishing, per request.
- [ ] Test all app surfaces and keyboard/touch paths in a real browser at phone, tablet, and desktop sizes; fix issues found.
- [ ] Make app status labels, data persistence, reset/export behavior, and prototype/native boundaries consistent everywhere.
- [ ] Accessibility pass: screen-reader names, keyboard focus/order, zoom to 200%, contrast, reduced motion, touch targets, and no horizontal scroll.
- [ ] Performance pass on representative low-end devices; measure startup, interaction latency, memory, and storage use.

**Exit gate:** all prototype interactions work in real browsers; automated tests pass; owner accepts prototype scope. This gate is not an installable-OS gate.

## Stage 1 — product and upstream scope decisions

- [ ] Confirm intended hardware, audience, languages, accessibility requirements, offline expectations, and minimum hardware.
- [ ] Inventory every requested OpenUltron and Master-peon feature, data flow, privilege, dependency, platform assumption, license, and risk. Review exact source commits and full license/notice files before any code import.
- [ ] Map the selected features into EL gaze as built-in apps/services. Do not omit a requested feature without owner review; document which built-in capabilities ship preinstalled but remain inactive until explicitly authorized.
- [x] Product direction set by owner: everything OpenUltron and MasterPeon can do should be available as normal built-in EL gaze OS features—including MasterPeon's account/payment/selfie flows and OpenUltron channels/integrations. The owner also requested face recognition/scan. Reviewed OpenUltron docs describe Voice ID, not face recognition. A consent-based local face verification feature is now an additional EL gaze requirement; do not claim faces can reliably determine lying. The source features, dependencies, licenses, platform ports, data flows, and safe implementation boundaries still require an audit; report blockers rather than silently omitting functions.
- [ ] Define release/support policy, update cadence, privacy policy, incident response, and security-contact process.
- [ ] Select the LTS image at build kickoff based on current support, installer/recovery capability, hardware support, update path, and package availability; pin image digest and package versions. Current recommendation: evaluate Ubuntu Desktop 26.04.1 LTS first, but do not lock the base until a clean VM build and update/recovery tests pass.

**Exit gate:** signed-off product scope, threat model, base-image decision, license inventory, and supported device matrix.

## Stage 2 — build pipeline and disposable VM

**Owner target direction:** “do all” means plan support across x86-64 and ARM devices, not just one machine. Build and validate a disposable x86-64 VM reference image first, then add ARM64 build/test coverage and device-specific qualification. Do not promise every model/device until its hardware matrix passes.

- [x] Add an experimental Debian Live x86-64 recipe (`image/live/`) and local build script (`scripts/build-vm-image.sh`) using Debian packages. This is scaffolding, not a verified image.
- [ ] Create a fully reproducible image build from verified official signed base artifacts and repositories.
- [ ] Add SBOM generation, package provenance, dependency/license scanning, secrets scanning, vulnerability scanning, and build logs that exclude secrets.
- [ ] Create disposable UEFI x86-64 VM images and snapshot/rollback test harness. Test secure boot policy and VM graphics/storage/network drivers.
- [ ] Add ARM64 image build and test strategy, then validate supported ARM boards/devices individually.
- [ ] Build an initial image that boots to a standard recovery desktop. Do not partition or modify a host drive.
- [ ] Add clean-build reproducibility checks and a documented local build command.

**Exit gate:** two independent builds produce equivalent artifacts; image boots in a disposable VM; snapshot restore and recovery are demonstrated.

## Stage 3 — native shell and system integration

- [ ] Implement the shell as a native Wayland-compatible desktop/session component (not an HTML file embedded as the whole OS). Choose framework after a short prototype and accessibility/performance evaluation.
- [ ] Integrate standard Linux services and portals for files, notifications, settings, audio, display, accessibility, power, and app launching.
- [ ] Provide app search, workspace/window management, taskbar/launcher, lock screen, logout, shutdown, and crash recovery.
- [ ] Preserve a standard desktop/recovery session and a way to disable or reset EL gaze shell settings without losing user data.
- [ ] Implement keyboard, pointer, touch, screen-reader, high-contrast, large-text, reduced-motion, and localization behavior.

**Exit gate:** cold boot, login, basic desktop use, suspend/resume where supported, logout/shutdown, and shell recovery pass in the supported VM matrix.

## Stage 4 — built-in apps and data handling

- [ ] Ship a maintained browser, file manager, text editor, office suite with DOCX/XLSX interoperability, calculator, calendar/clock, archive tool, screenshot utility, image/media viewer, accessibility tools, help, and software updater/center.
- [ ] Keep EL Notepad/Writer/Sheets browser demos as prototypes until native equivalents have documented formats, import/export, autosave, data-loss protections, and compatibility tests.
- [ ] Define user-data locations, quotas, backups, restore, migration, export, and uninstall behavior. Test power loss and full-disk handling.
- [ ] Sign app packages and updates; show publisher, permissions, network/data access, and removal/rollback actions.

**Exit gate:** ordinary users can complete common productivity tasks, import/export standard files, install/update/remove apps, and recover user data in tested VMs.

## Stage 5 — privacy, security, and integrations

- [ ] Enforce least privilege with OS permission portals and sandboxing; UI declarations alone do not count as enforcement.
- [ ] Add an explicit permission broker for microphone, camera, screen capture, filesystem, network, automation, and device-control capabilities; display ongoing activity and a global stop control.
- [ ] Default assistant and automation off. Require confirmation for external communication, installation, deletion, purchases, account/security changes, and other impactful actions.
- [ ] Audit OpenUltron source/dependencies and Windows-specific APIs; use mock providers first. Implement the assistant as a built-in EL gaze capability behind a documented adapter, with explicit consent and per-capability controls.
- [ ] Audit Master-peon source/dependencies and implement its requested features as built-in EL gaze Security Lab capabilities. Run tools in a dedicated isolated environment with explicit target scope, authorization confirmation, human approval for high-impact actions, logs without secrets, resource limits, and an immediate stop control. The lab is preinstalled/available in the OS but does not run automatically or receive unrestricted host access.
- [ ] Complete threat model, abuse cases, dependency review, penetration test of the OS interfaces, and incident-response plan.

**Exit gate:** independent security/privacy review; permission revocation and emergency stop verified; no privileged actions occur without the intended policy path.

## Stage 6 — installer, updates, recovery, and device QA

- [ ] Implement installation only after the VM image, data model, encryption, recovery, signing, and update paths are stable.
- [ ] Make target-disk identification unambiguous; default to non-destructive behavior; require informed confirmation for erasure; test backups and recovery.
- [ ] Test signed updates, interrupted updates, rollback, failed boot, rescue media, reset, and security-key rotation.
- [ ] Validate Wi-Fi, Bluetooth, audio, graphics, storage, power/sleep, printers, accessibility hardware, external displays, and firmware interactions on a declared device matrix.
- [ ] Measure boot, application launch, battery/power behavior, memory, storage, and network usage on minimum/recommended hardware.

**Exit gate:** install/update/rollback/recovery and hardware compatibility tests pass with no data-loss or untrusted-update blocker.

## Stage 7 — release and maintenance

- [ ] Finalize trademark/name review, licenses/notices, privacy documentation, support boundaries, end-user terms, release notes, and accessibility statement.
- [ ] Produce signed images and checksums, publish source/build instructions and SBOM, document known issues, and test downloads/media verification.
- [ ] Establish security update service, vulnerability disclosure, incident response, supported release window, deprecation, and end-of-life process.
- [ ] Run release-candidate testing and obtain explicit owner approval before any public publication or installation on real hardware.

**Exit gate:** all previous gates pass; owner approves the specific release artifact and publication/installation action. GitHub remains untouched until the owner explicitly approves a push.

## Known current blockers

- This workspace contains the static HTML prototype and an experimental Debian Live x86-64 build recipe. It still has no verified bootable image, native EL gaze session, installer, update service, or OS permission broker. The recipe was not buildable here because `live-build` and QEMU are absent and the workspace user is unprivileged.
- The app launcher interactions have not been confirmed working in the user's mobile preview. The owner asked to leave this part for later.
- Upstream project inventories and exact-commit license/dependency audits are incomplete.
- No VM boot, install, hardware, recovery, accessibility, or security validation has been run.
