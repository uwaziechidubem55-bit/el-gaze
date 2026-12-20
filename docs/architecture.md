# EL gaze architecture (initial proposal)

## Target

A Linux-based x86-64 desktop distribution developed and tested inside a virtual machine first. This is a deliberate foundation choice, not a claim that an installable OS exists yet. Hardware targets, base distribution, and boot strategy remain decisions to validate.

## Layers

1. **Base system:** maintained Linux distribution, signed updates, recovery partition/image, least-privilege defaults.
2. **EL gaze shell:** accessible, voice-first desktop surface; app launcher, workspace/task view, device/privacy controls, and a clear AI activity indicator.
3. **AI integration:** an adapter boundary around OpenUltron's assistant functions. The upstream project describes a Windows app; Linux viability, dependencies, and individual functions must be audited before choosing native port, compatibility layer, or separate VM. Never silently enable desktop control.
4. **Built-in capability/workflow layer:** OpenUltron and Master-peon capabilities are first-class, preinstalled EL gaze features—not optional third-party downloads. OpenUltron is the integrated assistant surface. Master-peon tools are available from the built-in Security Lab, but execute in a dedicated, isolated Kali/container/VM environment with explicit target scope, authorization confirmation, resource limits, audit logs, and a stop control. Built-in does not mean silently active or host-privileged; each capability remains off until the user explicitly starts it.
5. **Safety and consent broker:** permissions per capability; clear target/scope selection; confirmation for destructive, external, or irreversible actions; audit logs with secrets excluded.

## Initial feature principles

- Local-first where practical; disclose every network/API connection.
- User-visible microphone, screen-capture, and automation indicators with immediate stop controls.
- AI may suggest actions; consequential actions require user approval.
- Security tools work only against owned or explicitly authorized lab targets; no stealth, persistence, or unattended exploitation features.
- Updates are signed, reversible, and staged; VM snapshots are the first recovery mechanism.
- Accessibility: keyboard-only operation, screen-reader semantics, scalable type, captions, and configurable voice interaction.

## Decisions still needed

- Base distribution and desktop framework.
- Which precise OpenUltron assistant functions are in-scope and portable.
- Which Master-peon features count as "other functions" and should be included.
- Offline/local model and hardware requirements.
- Whether the first deliverable is a VM image, installable ISO, or both.
