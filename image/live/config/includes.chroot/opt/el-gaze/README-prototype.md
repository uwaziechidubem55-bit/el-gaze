# EL gaze

**A focused desktop environment for thoughtful, everyday work.**

EL gaze brings a clean desktop shell, practical productivity tools, and privacy-conscious controls together in one cohesive experience.

## Overview

The project is currently in early development. It includes a browser-based desktop shell and an experimental virtual-machine image recipe. It is not yet a complete operating system, production installer, or native desktop session.

## What’s included

- Desktop shell with a Start panel, taskbar, system tray, and clock
- Vertical app navigation and a searchable app shelf
- On-device search across built-in app information and saved notes
- EL Notepad, EL Word, and EL Excel starter tools
- Wallpaper controls, calculator, and appearance settings
- EL-branded startup, lock, sleep, and resume presentation states
- Experimental x86-64 virtual-machine image configuration

## What’s in development

EL PowerPoint, EL Assistant, advanced workspace management, native file operations, software installation, and deeper system integration are not yet complete. Planned and preview entries in the interface are not finished features.

## Run the desktop shell

From the repository root, start a local static server:

```sh
python3 -m http.server 8000
```

Open <http://localhost:8000/apps/shell/> in a modern browser.

The browser shell stores supported preferences and documents in browser storage on the current device. It does not provide unrestricted access to host files, run system commands, or connect to a live assistant service.

## Development checks

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
node tests/test_search_core.cjs
node tests/test_spreadsheet_core.cjs
```

## Project structure

- `apps/shell/` — desktop shell and browser-based app experiences
- `assets/` — EL gaze visual assets
- `docs/` — product, architecture, privacy, and development documentation
- `image/` — experimental virtual-machine image configuration
- `scripts/` — development and image-build utilities
- `tests/` — shell, search, spreadsheet, and safety checks

## Product principles

- **EL-first:** use consistent EL gaze design and product language.
- **Local-first:** keep user content on the device by default.
- **Clear consent:** make sensitive capabilities opt-in, visible, and easy to stop.
- **Safe by default:** constrain system actions and require clear confirmation for consequential changes.
- **Honest status:** distinguish available features from previews and planned work.

## Contributing and distribution

Keep changes focused, tested, accessible, and consistent with EL gaze privacy and safety principles. Review the repository license and applicable dependency notices before redistribution.
