# EL gaze session activation contract

**Status:** implementation specification only. The repository is still a browser prototype; there is no native wake-word listener, systemd service, permission broker, camera service, or desktop session manager yet. `./call EL` is a fail-closed CLI stub until the native service is implemented.

## Owner requirement

All OpenUltron, MasterPeon, and EL gaze features must be built into the OS as normal features—not separate downloads. The user wants one Settings-based setup, like enabling Siri on iPhone: enable the EL assistant/voice interface, then talk naturally to reach the built-in features. Features should already be present in the OS; Settings governs whether EL voice access and each feature/integration/device permission is enabled. Do not make the user install a feature just to make it available. Do not interpret enabling EL or saying “EL” as blanket authorization to silently operate every sensor, account, or high-impact action.

## Settings control model

- **EL assistant master switch:** Settings → EL Assistant has a clear On/Off control, activation phrase and language options, microphone disclosure, visible status, and a push-to-talk alternative. Turning this on enables the voice interaction pathway; turning it off disables wake detection and session audio. No separate `call` command should be required for ordinary voice use once the native feature is implemented.
- **Built-in feature catalog:** OS features and upstream-derived capabilities ship in the OS image and appear in Settings/launcher even when not enabled for voice. Each category has an enable switch and concise explanation (for example: OS control, terminal/lab, browser, communications, smart home, camera/face matching, cloud providers, mining). Do not disguise unavailable integrations as installed; show readiness/dependency status and any required setup.
- **Connector/device setup:** accounts, cloud providers, messaging channels, smart-home hubs, and devices have their own explicit link/pair and revoke controls. Local-only features should work without account linking where feasible. Show what information may leave the device before enabling a cloud integration.
- **Sensitive capabilities:** camera, face enrollment/matching, voice profile, screen capture, terminal/security-lab execution, payments, message sending, mining, and other high-impact operations have clear separate controls, status indicators, limits, and revocation. The user can preconfigure capabilities in Settings, but enabling them does not remove action-specific confirmation for consequential operations.
- **Settings are the source of truth:** the assistant checks the current OS permission state at the time of action; prompt text, learned preferences, an earlier wake, or a voice imitation cannot override disabled settings. Provide a single “disable EL and stop activity” control plus per-feature disable.

## State model

1. **Installed:** the app/service and reviewed tool capability are part of the OS image.
2. **Available:** visible in the launcher, can be opened, and meets its dependency/health checks.
3. **Session-ready:** after “EL”, the assistant UI and allowed session context are active; all built-in features can be addressed by the user.
4. **Capability-active:** a sensitive sensor/integration is operating now, with a visible persistent indicator and stop control.
5. **Action-authorized:** a concrete side effect (scan, send, pay, install, delete, control desktop) has been described and explicitly confirmed by the user.

Waking the assistant grants session readiness, not every capability permission and not action authorization.

## Conversational whole-OS control and “EL sleep”

The product goal is a hands-free, natural-language control layer across the whole OS—not merely a chat window. Once an EL session is active, the user should be able to ask for any installed, supported feature by speaking, including opening/using OS apps, searching, editing documents, managing settings, controlling supported smart-home devices, using OpenUltron channels/connectors, and invoking MasterPeon security-lab tools. The assistant should route requests through a capability registry and OS permission broker, explain unavailable/unsupported features, and report completion or failure plainly. “Everything” means every reviewed and installed capability is reachable through voice; it does not mean unrestricted host/root access or silently granted third-party permissions.

- **Session commands:** “EL” starts the interaction session; “EL sleep” suspends the assistant and returns control to the normal OS desktop; “EL wake” or “EL” can resume it. “EL sleep” must cancel queued unstarted actions and stop active assistant capture, desktop control, and cancellable jobs, confirming any job that cannot be safely stopped. Provide the same behavior from a visible Sleep/Resume control and global shortcut.
- **Microphone semantics:** after sleep, the session microphone and speech processing stop. A minimal wake-word listener may remain only if the user separately enabled it in Settings; show a distinct indicator and offer a hard mute that disables even wake detection. With wake detection off, there is no background listening.
- **Natural-language routing:** resolve the user’s intent, name the target and meaningful consequences before acting, and use a voice confirmation that is specific enough to bind to that action. Avoid making the user repeat low-risk navigation steps. Settings and individual integrations can define session-scoped grants for repeated low-risk actions; grants are visible, revocable, scoped by action/target and expire when the user chooses or the session ends. They may not cover payments, sending messages, destructive changes, credential use, security scans, privilege escalation, mining, or other high-impact operations.
- **Phone and home control:** provide adapters for supported local OS APIs and explicitly paired smart-home platforms/devices. Pairing, account linking, device discovery, permissions, and cloud data sharing are disclosed and separately approved. A voice request such as “turn off the living-room light” acts only on a known, paired target; ambiguous devices are clarified first. The assistant must not claim control of hardware or services that have not been integrated and authorized.
- **Terminal and MasterPeon:** voice can compose and launch approved terminal/security-lab tasks, narrate the plan and status, and offer spoken cancellation. Commands execute through a typed capability API and isolated lab VM, never by interpreting arbitrary model-generated text as a host shell command. Show the exact command/target and expected effects; require confirmation per high-impact action. No host root shell, credential disclosure, out-of-scope target, or silent destructive command. “EL sleep” stops the voice session; it does not silently abandon an irreversible operation—report status and require safe cancellation/continuation choice.
- **Continuity and status:** keep the user informed of which feature is active, what is listening/capturing, whether a task is local or cloud-backed, and what remains in progress. A global “stop” command and physical/UI stop control must interrupt cancellable actions regardless of which feature owns them.

## “EL” wake behavior

- Wake-word detection is a local, minimal always-on listener only if the user enables voice wake in Settings. Clearly disclose microphone use, show a microphone state indicator, provide a physical/UI mute and a global stop shortcut, and support a push-to-talk alternative.
- Wake action starts the assistant interaction session and renders all installed feature categories as available; it must not start face scanning, screen capture, desktop automation, a pentest job, a network search, a payment, an email send, or a terminal command.
- A single phrase “EL” cannot implicitly approve consequential actions. Read back intended action, target/recipient/amount where applicable, and ask for confirmation. A declined/timed-out confirmation has no side effect.
- The session can be ended by saying “stop, EL”, pressing the global stop shortcut, using the visible End session control, or muting the microphone. Ending a session cancels queued but unstarted jobs and stops active capture/control.
- `call EL` is a command-line activation request to the native session service, not a wake-word listener and not a bypass of the permission broker. Until the daemon and authorization layer exist, the command returns a clear “service not installed” diagnostic and does not change system state.

## Face and voice features

- **Face scanning/matching:** built-in optional, camera-off-by-default, on-device feature. Match only an explicitly enrolled/consenting profile (e.g. face sign-in); do not identify bystanders or run passive watchlists. Show camera-in-use state, store protected templates locally, allow immediate stop and permanent deletion, document liveness/spoof limitations, and require a separate factor for sensitive operations.
- **Voice identity:** voice profile enrollment is explicit, local, revocable, and never treated as sole authentication for high-risk actions.
- **Deception research mode:** may be included as an opt-in research/education capability using consented participants or validated public benchmark data. It must label outputs as experimental model-pattern results, not truth assessments. No “liar” verdict, personal deception probability, law-enforcement/employment/legal use, or automatic adverse action.
- Face/voice processing must not be active merely because the assistant session was woken.

## MasterPeon/Security Lab

- Full requested tool capability catalog ships built in, but all jobs execute only in a dedicated, resettable lab VM or equally strong isolation boundary—not through an arbitrary shell on the user's host.
- Require an explicit authorized target/scope, show the exact planned action and its effects, enforce resource/time/network limits in the broker (not in prompt text), and provide an immediate stop.
- The “EL” wake phrase does not start a scan. Each job requires its own user confirmation; destructive/high-impact jobs require stronger confirmation and a snapshot/reset path.

## OpenUltron integrations

- Wake-up must not silently enable cloud providers, Gmail, Calendar, Telegram, web search, or desktop control. User selects local/cloud provider and each connector separately; disclose what data leaves the device and to whom.
- For email/payment actions, show exact content/recipient/amount before explicit confirmation. Never transmit payment credentials or one-time codes through model prompts.
- PC Pilot actions use the OS capability broker, explain the proposed operation, scope control to the current user session, and have a global stop.

## Engineering acceptance tests

- “EL” activates the session UI and reports all built-in feature health/availability without turning on camera, screen capture, remote connectors, or security jobs.
- With wake mode disabled, no background microphone access occurs; with enabled mode, the indicator/mute/stop behavior is observable and tested.
- Face camera remains off until a separate opt-in flow; unknown/unconsented people are never enrolled automatically; delete removes all profile templates.
- An experimental deception result never appears as a claim that a person lied; unsupported use cases are blocked with a clear explanation.
- Every MasterPeon tool executes inside the isolated lab only; forged scope, host path/network, quota, timeout, and cancellation tests are enforced server-side.
- Every network connector and external side effect has per-provider consent and an auditable, redacted event record.
- The `call` CLI cannot invoke arbitrary commands or skip the session service/permission broker; if the service is absent, it fails closed.
