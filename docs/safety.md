# Safety, privacy, and authorized-use policy

EL gaze is intended for its owner's computer and authorized test environments.

## Computer control

- Desktop automation is off until explicitly enabled by the user.
- Require a visible session indicator and a global stop/pause shortcut.
- Require a confirmation step before deleting, sending, purchasing, installing, changing security settings, or submitting information externally.
- Never request or type account passwords, payment-card details, or one-time codes through an AI action flow.

## Security testing

- Security-testing features are for systems the user owns or has explicit written authorization to test.
- Require a declared target and scope before any scan or test; prefer an isolated lab VM/network.
- Keep high-impact tools disabled by default and require confirmation for potentially disruptive operations.
- Do not add stealth, credential theft, persistence, evasion, or unattended exploitation workflows.
- Provide clear logs and a stop mechanism; exclude secrets from logs.

## OS installation and data

- Prototype in a disposable VM with snapshots.
- No disk formatting, partitioning, or bootloader changes during development.
- An eventual installer must clearly identify target disks, explain data loss, require explicit confirmation, and provide backup/recovery guidance.
