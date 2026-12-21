# EL gaze roadmap

This roadmap describes product work for the EL gaze desktop environment. Status reflects the current repository, not a release promise.

## Desktop experience

- [x] Establish the browser-based desktop shell, Start panel, taskbar, system tray, and clock.
- [x] Add the vertical app navigation and searchable app shelf.
- [x] Provide local search, wallpaper controls, and a keyboard-accessible shell foundation.
- [ ] Refine desktop interactions, window behavior, notifications, quick settings, and accessibility.
- [ ] Complete responsive layout and test on current desktop and mobile browsers.
- [ ] Improve startup, lock, sleep, and resume flows with clear state and privacy indicators.

## EL gaze apps

- [x] Provide starter experiences for EL Notepad, EL Word, EL Excel, and Calculator.
- [ ] Expand document and spreadsheet editing, file export, and recovery.
- [ ] Build EL PowerPoint as a complete presentation tool.
- [x] Add EL Assistant's offline help and opt-in local Ollama chat (no cloud fallback; no command/device control). Upstream Jarvis projects have not been imported; further feature parity requires the exact project sources and compatibility/licensing review.
- [ ] Build EL Research Suite as preinstalled apps for flight/public audio data, wireless and map research, image matching and metadata, media analysis, archives, website privacy review, URL inspection, and defensive cloud monitoring. Add provider adapters only with clear network, privacy, licensing, and authorization controls.
- [x] Add EL Hologram Studio concept viewer/exporter (2D four-panel screen simulation only).
- [ ] Add real-time 3D assets, hardware-specific hologram calibration, and validated device output; requires target hardware and specialist validation.
- [ ] Build secure app installation, update, and removal flows.

## Platform

- [x] Maintain a development-only virtual-machine image recipe.
- [ ] Validate boot, recovery, updates, hardware support, and installation behavior in disposable virtual machines.
- [ ] Define native service boundaries and a permission model before enabling device access.
- [ ] Add integration tests and release checks for each platform milestone.

## Release principles

- Keep user data local by default and explain any data transfer before it occurs.
- Make camera, microphone, screen access, and automation opt-in, visible, and easy to stop.
- Keep privileged actions constrained and confirmed by the user.
- Label planned, preview, and available features accurately.
- Treat generated images and concepts as design artifacts, not validated or manufactured products.
