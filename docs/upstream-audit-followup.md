# OpenUltron and MasterPeon static audit follow-up

**Snapshot date:** 2026-12-20  
**Scope:** read-only static inventory and risk triage of pinned upstream snapshots. This is not a security certification, dependency audit, test report, or integration approval.

## Scope and integrity

- MasterPeon: `uwaziechidubem55-bit/Master-peon`, commit `723b4902ff7be1fd227d3f23b535faf26d390775`.
- OpenUltron: `codeWithNitish01/OpenUltron`, commit `3fd7ad9bf5674bc1758ddd3f2faf1a9da2704c50`.
- Checkouts are under `/home/user/audit-work/`; they remain separate from `/home/user/el-gaze`.
- No upstream program, installer, container, package build, test suite, or generated script was run. No code was copied or integrated. No VM was started.

## Findings and implications

1. **Capability scope is extensive.** OpenUltron's checkout contains approximately 2,292 files / 163 MB, including about 55 agent, 34 channel, 41 connector, 18 inference-engine, 58 tool, 18 skill, and 16 mining Python files. Its `pyproject.toml` has 22 core dependencies and about 50 optional dependency groups; Python, Node, and Rust lockfiles are substantial. Source layout includes local/cloud inference, agent/planner frameworks, shell and code execution, browser/Pilot control, voice capture/wake-word/TTS/Voice ID, many messaging channels, external-service connectors, memory/search, workflow/scheduling, MCP/A2A, learning/evaluation, HUDs, telemetry, and Pearl Proof-of-Useful-Work mining. This is a portfolio of features, not one installable voice-assistant capability.
2. **Mining must be treated as a high-impact opt-in capability.** Pearl is actual blockchain/proof-of-useful-work mining with wallet/payout address, node RPC credentials, CPU/GPU/sidecar providers, and job controls. It should be dormant by default, clearly disclose resource/energy costs, enforce quotas and explicit start/stop consent, and never be triggered by “EL” alone.
3. **Voice ID is not authentication.** The sampled implementation uses speaker embeddings and a similarity threshold. Its documented short-clip path (<0.8 seconds) passes the utterance through, and model errors fail open. It must not authorize accounts, privileged actions, or be represented as proof of identity.
4. **Face recognition is not supplied by the sampled OpenUltron tree.** The inspected sources include voice identification and visual/avatar-related features, but no face identity-matching subsystem was identified. Face scan/matching is therefore a separate EL gaze requirement, subject to explicit camera consent, local enrollment controls, visible camera status, deletion/reset, and no use as a sole authorization factor. Face-derived “lie detection” is not a reliable capability and must not be promised.
5. **Execution needs a dedicated threat-model review.** OpenUltron's host shell tool uses `shell=True` in the Python implementation after tool confirmation/capability checks; separate Docker-scoped execution, code-interpreter, and Pilot desktop-control surfaces also exist. Confirmation metadata is not proof that all paths enforce user consent. Trace dispatch, permissions, Rust/Python parity, prompt-injection defenses, output handling, sandboxing, and cancellation before enabling any execution feature.
6. **External communications and connectors create data egress.** Each channel/connector requires a per-service opt-in, credential vaulting, destination allowlists where practical, visible activity, revocation, and a plain-language account of what data leaves the device. They are not enabled just because the source package contains them.
7. **Telemetry is presently hard-disabled in sampled OpenUltron code.** `is_analytics_enabled()` returns `False` unconditionally and the frontend analytics wrapper is a no-op. Keep EL gaze offline-by-default and independently inspect install/update/provider flows for other network beacons.
8. **Licensing and provenance remain unresolved.** Repository-level Apache-2.0 and NOTICE alone do not establish rights for every optional dependency, model/voice/face asset, external API, channel, Docker image, or mining component. Generate per-feature SBOMs and license/provenance reports before reuse; exclude unreviewed artifacts from release images.
9. **MasterPeon remains preliminary.** Static review found permissive wildcard CORS, default `change-me` secret/admin settings, a static selfie-serving route, an admin `/run-tool` path described as bypassing the queue, payment-provider calls, and terminal/process execution. These are triage flags, not confirmed exploitable vulnerabilities. Full auth/session and object-level authorization analysis, route-to-UI review, payment state-transition review, media retention/access review, and safe tests are outstanding. Do not run live transactions or expose its server.

## Integration posture

Do not copy either project wholesale into the OS. Build an EL gaze-owned capability registry and permission broker; keep each feature isolated and disabled until its threat model, license/provenance, dependency footprint, data flow, offline behavior, accessibility, tests, and rollback plan are accepted. “Normal OS unless `call` is invoked” remains the requested interaction boundary; `call` currently remains a safe CLI stub and does not start a native session or activate devices. A wake phrase may request a session, but cannot grant camera, microphone, account, payment, shell, mining, or other privileged consent.

## Next audit work

- Produce complete dependency SBOM/license/provenance reports for both pinned snapshots and each selected optional feature.
- Map OpenUltron entry points, command dispatchers, Python/Rust execution parity, permission checks, and external data flows; audit wake-word behavior separately from voice ID.
- Build a feature-by-feature mapping against EL gaze requirements and record disposition: implement natively, adapt an isolated library, defer with explicit reason, or reject with blocker.
- Complete MasterPeon route-to-UI review and design a non-live test plan for auth, payments, media/selfies, admin actions, shell/tool execution, and CORS.
- Keep launcher's known preview/tab issue explicitly deferred to the user as requested; do not revisit it.
