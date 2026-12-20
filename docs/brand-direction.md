# EL gaze visual identity and OS inspiration

## The selected mark

The selected icon is `assets/el-gaze-symbol.png`: four separated blue-to-cyan fins meeting around an open center. It uses no initials. The intended meaning is four-way focus, modular workspaces, a horizon/lens, and room to grow. It is an original generated concept for EL gaze, not a Windows-style pane mark or a copy of another platform's silhouette. It still needs vector redraw, small-size legibility review, monochrome and high-contrast variants, and a trademark/search review before commercial release.

## Product-design references by OS family

EL gaze does not reproduce one platform's interface. It borrows broad interaction lessons:

- **Windows:** familiar desktop/task context, broad PC hardware expectations, practical window/app switching.
- **macOS:** clear hierarchy, deliberate typography, polished system-wide transitions.
- **Linux/GNOME/KDE:** modularity, keyboard-driven workspaces, openness and replaceable components.
- **ChromeOS:** a discoverable universal launcher and simple app/task entry point.
- **Android/iOS:** touch-friendly targets, responsive layouts, permission prompts, and accessible scaling.
- **BSD/Unix systems:** explicit system state, composable components, and security-minded defaults.

These are principles, not copied assets, exact layouts, or compatibility promises. A Windows 11 Start/taskbar customization walkthrough was also consulted as interaction reference, not as a visual template: [Tech Tips for Windows 11 — Start menu & taskbar](https://www.youtube.com/watch?v=ktEJ_a_ueZI).

## EL gaze's own direction: Horizon Workspace

- The home canvas is nearly empty: a user-changeable wallpaper, the EL gaze mark centered on screen, and a compact icon-only taskbar.
- The taskbar launcher opens the **Horizon App Shelf**, which rises from the bottom and groups Pinned apps, All apps, and Spaces. Its sliding dot and label reveal are original motion details around a familiar app-launch pattern.
- A local-first universal search lives inside the app shelf/search panel, not as persistent promotional copy on the home screen.
- App modules are grouped by a user's task/workspace; planned tools are labeled instead of pretending to be installed.
- Focus states, large touch targets, a one-hue blue/cyan palette, and legible status copy work across mouse, keyboard, and touch.
- The **Horizon Align** boot intro uses the four-fin mark and a four-part progress bar to bring the workspace into focus. It is a visual concept only; real firmware boot work comes later.
- Wallpaper Studio offers four built-in scenes and a local image picker. In this HTML prototype, a chosen custom image is stored in this browser only.
- AI has a clear place in the shell but remains inactive until its data and permissions are configured.

The current HTML remains a shell concept. Native windowing, touch interaction, screen reader behavior, and hardware-specific behavior require testing in the planned Linux VM and on real devices.
