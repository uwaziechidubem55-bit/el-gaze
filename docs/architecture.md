# EL gaze architecture

## Current implementation

The repository contains a standalone browser shell, local-first app experiences, a small search core, tests, and an experimental virtual-machine image recipe. The shell is implemented in `apps/shell/index.html`; its static assets are stored in `assets/` and `apps/shell/`.

## Intended platform layers

1. **Desktop shell:** desktop surface, Start panel, taskbar, app windows, system tray, accessibility, and session states.
2. **Apps:** independent EL gaze experiences with declared capabilities and consistent lifecycle behavior.
3. **Local data:** user-controlled storage, export, recovery, and deletion.
4. **Permission services:** native mediation for device access, network access, and system actions.
5. **Platform services:** installation, updates, recovery, diagnostics, and hardware support.

## Boundaries

The current browser shell is not a native desktop session. UI controls must not claim access to host capabilities they do not possess. Future native integrations should use narrow, documented interfaces, explicit user consent, observable state, and revocable grants. The assistant must not interpret generated text as a privileged command.

## Validation

Use unit and smoke tests for app behavior, then validate native services and image builds in disposable virtual machines. Document limitations and recovery steps for every release candidate.
