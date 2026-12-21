# EL gaze completion plan

## Desktop and platform

- Integrate shell controls with native desktop/session services; validate taskbar, notifications, quick settings, workspaces, window management, lock, suspend/resume, and accessibility on supported hardware.
- Design and implement native permission mediation for files, camera, microphone, screen, accounts, and network services.
- Implement secure updates, backup, rollback, diagnostics, and recovery with documented failure handling.
- Define supported hardware, minimum requirements, and installation/recovery procedures.

## Apps and integrations

- Expand local Files vault into safe native file management with explicit grants.
- Extend Word, Excel, and PowerPoint imports, formatting, media, and desktop-office compatibility; validate exported OOXML in office suites.
- Add opt-in model/runtime installation and voice/provider configuration with precise data disclosure.
- Implement remaining Research modules only with reviewed providers, attribution, consent, limits, and lawful-use safeguards.
- Review MasterPeon tool licenses, package sources, platform support, isolation, and authorization boundaries before adding tools beyond the current terminal starter set.

## Validation and release gates

The current workspace tests source behavior but cannot replace a built-OS test. A release candidate requires a reproducible Debian image build, QEMU boot tests, update/recovery tests, accessibility review, package/licensing review, signed artifacts, and a documented security response process. Do not describe a planned or unverified capability as release-ready.
