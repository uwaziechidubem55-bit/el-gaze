# EL gaze — Requested integrations and intended assistant behavior

This is the canonical working inventory for the integrations the user named. When the user refers to “the projects,” “the 12,” “the assistant,” or “all their features,” use this list unless they update it.

## Named projects

1. **OpenUltron**
2. **MasterPeon**
3. **Jarvis Desktop Voice Assistant** (Jarvis)
4. **Javis OS** (user calls it Jarvis OS)
5. **EL Hologram Studio** (the hologram one)

## The 12 research tools/services

1. ADSB.lol
2. Broadcastify
3. WiGLE.net
4. Overpass Turbo
5. TinEye
6. Jimpl
7. Forensically
8. Wayback Machine
9. URLScan.io
10. Blacklight
11. CanaryTokens
12. GrayHatWarfare

## User's intended experience

The user wants EL gaze to be the unified entry point: after the user calls “EL” and EL responds, the user should be able to ask naturally for a task and have EL select the relevant named capability based on what was asked, instead of treating these as unrelated roadmap cards or requiring the user to open each project's app manually. The requested assistant should expose the useful features of all five projects and all twelve research tools/services through one intent-aware EL experience.

Product constraints the user stated:

- No payment flow from MasterPeon in EL gaze.
- No MasterPeon signup/registration flow in EL gaze.
- No subscription, tier/paywall gates, artificial usage caps, or intentionally disabled requested features.
- The user wants feature execution to be governed by terms and conditions and accepts that terms do not technically stop misuse.
- The user wants OS features available without EL gaze login.
- Do not push changes without approval.

For development status, distinguish “code is present” from “feature is installed, runnable, connected to EL conversation routing, and tested.” Do not claim full integration or working wake-word behavior without verifying it.

## Current implementation status (2026-12-20)

### Named projects

| Item | Current state in workspace | What is not yet verified / integrated |
|---|---|---|
| OpenUltron | Apache-2.0 upstream source is vendored at `vendor/openultron/`; EL gaze has an opt-in per-user installer/launcher, a shell entry, and an app-menu launcher. Installer checks Python 3.11–3.13 and Node.js 22+. | Not installed or run. This workspace has Node 20, so the HUD setup cannot run here. No conversational dispatch from EL to its tools yet. Upstream Windows-only orb/Pilot features are not available on the current Linux target. |
| MasterPeon | Modified GPL source is at `vendor/masterpeon/`. Payment/registration flows remain excluded; all-tools/no-cap defaults retain broad capability. Added `docker-compose.el-gaze.yml` with generated per-user secrets, blank provider keys, no public Caddy ports, and loopback-only API binding; CLI lifecycle commands live in `el-gaze masterpeon`, with consent-gated local start/status/stop controls and an authenticated chat panel in the MasterPeon view. The panel stores its bearer token in page memory, requires per-request disclosure acknowledgement, and displays tool requests as pending rather than executing them. | Not built or started. No end-to-end login/API test or VM validation. Main EL chat routes/prefills the authenticated MasterPeon panel; the panel sends per-request-consented chat and shows requests; tool execution still requires explicit admin approval/scope confirmation. Authenticated terminal API still runs arbitrary shell commands; keep loopback-only and protect the local account. |
| Jarvis Desktop Voice Assistant | Vendored source and opt-in per-user install/launch commands exist. | Voice/text launch controls and conversational routing now start the installed assistant in a visible terminal; voice launch is consent-gated for microphone and Google Web Speech disclosure. Not installed or VM/hardware-tested. |
| Javis OS (“Jarvis OS”) | Vendored source and opt-in installer/launcher exist; installer configures loopback service/login and disables install ping. | The Javis view and explicit EL open/start request can start its already-installed user service and open the loopback dashboard; its own login remains required. Not installed or VM-tested; provider credentials and agent features are not configured. |
| EL Hologram Studio | Browser-based local hologram-style concept viewer/export flow exists in `apps/shell/index.html`, with source/tests. | It is a four-panel visual simulation/export, not a real holographic display or hardware integration. |

### Twelve tools/services

| # | Capability | Current state |
|---:|---|---|
| 1 | ADSB.lol | Native bounded live-data adapter and consented EL shell flow; mocked tests exist. No map visualization or live-key-free production verification. |
| 2 | Broadcastify | Consent-gated official-site handoff. Not a native feed API/player; provider licensing applies. |
| 3 | WiGLE.net | Native bounded geographic search adapter with user-supplied credentials and disclosure; mocked tests exist. |
| 4 | Overpass Turbo | Native named-feature search plus read-only arbitrary Overpass QL with mandatory JSON output, 25-second/10 MB directive limits, bounded response, and consent; not a full visual query map/editor. |
| 5 | TinEye | Native API search from a public image URL with per-request key and credit disclosure; mocked tests exist, live access unverified. |
| 6 | Jimpl | Consent-gated official-site handoff; no native API integration. |
| 7 | Forensically | EL-native local image-analysis tools inspired by Forensically (metadata, JPEG difference, edges, residual, repeated-patch candidates, pair comparison). Not full upstream feature parity; findings are heuristic. |
| 8 | Wayback Machine | Native consented CDX lookup and capture metadata flow; provider/live verification remains outstanding. |
| 9 | URLScan.io | Native submit/result adapters with visibility choice and consent; mocked tests exist, live access unverified. |
| 10 | Blacklight | Consent-gated official-site handoff. EL gaze does not submit targets to Blacklight or retrieve results. |
| 11 | CanaryTokens | Consent-gated official-site creation handoff; token management remains provider-side. |
| 12 | GrayHatWarfare | Native scoped metadata-only search for an authorized user-entered bucket; does not retrieve object contents; mocked tests exist, live access unverified. |

## OS security and networking additions (workspace state)

- The image config enables the Debian Installer in live mode (`--debian-installer live`) and now includes Debian's desktop installer launcher, so users can start the installer from the live desktop. Debian's installer supports encrypted-LVM guided partitioning; actual option availability in this generated image still requires VM testing. Disk changes are destructive and require explicit installer confirmation.
- The live-image package list now includes Debian LUKS tooling (`cryptsetup`, `cryptsetup-initramfs`), GNOME Disks, WireGuard, and NetworkManager VPN plugins (OpenVPN, OpenConnect, strongSwan/IKEv2, VPnc, and L2TP). These package entries have not yet been verified by a live-image build.
- The EL Assistant now offers a consent-gated download of the reviewed Dolphin 3.0 8B model via local Ollama; its local-only service endpoint has a strict model allowlist and bounded status output. `el-gaze setup install ollama-runtime` optionally downloads the official latest-stable Linux install script and verifies its GitHub release asset SHA-256 digest before execution. The installer has not been run in this workspace; runtime downloads, system changes, and local inference remain VM/user verification items.
- EL gaze Settings has an encryption/storage section with actions for GNOME Disks, VeraCrypt (when installed), and Debian Installer. `el-gaze setup install veracrypt` is opt-in and fetches the official Debian 13 amd64 GUI `.deb` plus detached signature, validates the VeraCrypt PGP key against pinned fingerprint `5069A233D55A0EEB174A5FC3821ACD02680D16DE`, verifies the signature, then requests OS administrator authorization to install. The released binary is downloaded at install time rather than bundled. VeraCrypt is for supported encrypted containers/volumes; do not imply it encrypts the Debian system drive.
- Network Settings can launch NetworkManager's connection editor and show bounded active connection type/device status via the loopback local service. It does not expose saved connection names or credentials.
- Proxy Settings can save validated HTTP/HTTPS/SOCKS proxy environment variables and bypass hosts to the per-user `~/.config/environment.d/90-el-gaze-proxy.conf` file (mode 0600), apply them to EL gaze's local service process for subsequently launched apps, or clear them. This is not a system-wide tunnel: apps may ignore proxy environment variables, active apps need restart, and future session behavior depends on the desktop/session manager. Credentials in proxy URLs are rejected.
- Focused tests for network settings, local service, shell, and native setup: 54 passed, 18 subtests passed. The full project `tests/` suite: 97 passed, 47 subtests passed. ISO build and VM verification are pending; `live-build` is not installed in the current workspace environment.

## Overall status

The Research Suite has a mix of native adapters, local tools, and external handoffs. A first local intent router recognizes project and research capabilities from typed requests and user-started, one-utterance browser speech; it opens the relevant view/form and pre-fills some recognizable values. OpenUltron and Chrome have local launch flows; CanaryTokens and app-install requests can be routed/prefilled but still require the user's separate provider consent/action. The Start menu's All apps view now enumerates visible Linux .desktop launchers from user/system and Flatpak export directories; selecting one launches it through gtk-launch after validating the ID against the current installed list. Exact-name EL requests to open/launch/start/run one of those installed apps are also dispatched locally. This includes games exposed as desktop entries. Every discovered installed desktop launcher is also rendered as a directly launchable, scrollable shortcut on the desktop homepage (including games with desktop entries); the shell still cannot enumerate apps lacking a desktop launcher, and icons are currently generic. No app is installed merely by listing/searching; installations remain separate explicit actions. Voice settings now persist speech language and the explicit call phrase. Settings offers explicit-consent, on-device ECAPA-TDNN speaker enrollment/verification via SpeechBrain; raw audio is discarded and a learned embedding is stored in an owner-only local file. Install the optional CPU runtime with `el-gaze setup install speaker-recognition`; pinned model weights are downloaded from Hugging Face on first enrollment, while speech itself stays on-device. This uses SpeechBrain's ECAPA-TDNN VoxCeleb model; SpeechBrain code is Apache-2.0. Confirm model-weight and dataset terms for redistribution before shipping weights. It is probabilistic speaker verification and not sufficient alone for account authentication. Biometric Settings delegates to the host account/settings launcher when found; EL gaze does not access/store biometric samples and has no EL-specific biometric sign-in configured. Jarvis now has a local voice/text launch route, and Javis OS can start its installed local service and open its dashboard from an explicit EL request. Javis task/agent dispatch is still handled inside its own authenticated dashboard, not EL chat. MasterPeon requests still require sign-in, per-request data-flow consent, and explicit admin approval before a tool runs. Continuous offline wake phrase (“EL”) is not implemented; end-to-end operation across the inventory is not verified. Latest repository tests: 91 passed, 41 subtests passed; these do not verify the VM image or installed-app launching in a full desktop session.
