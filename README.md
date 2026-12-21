# EL gaze

**A personal computing environment shaped around focus, creativity, and control.**

EL gaze is envisioned as a complete desktop platform: a calm, capable place to work, create, communicate, and explore ideas—with privacy and user choice at its foundation.

## The vision

EL gaze will bring the everyday essentials of a computer into one considered experience. A responsive desktop, a flexible app library, and connected workflows will help people move naturally between focused work and creative exploration.

The platform will be designed to feel coherent from first startup through daily use. Its visual identity, system controls, apps, and assistant experiences will be made for EL gaze rather than assembled as disconnected parts.

## What EL gaze will offer

### A considered desktop

A customizable desktop will bring together a searchable Start experience, taskbar, system tray, notifications, quick settings, workspaces, and adaptable windows. Keyboard, pointer, touch, and accessibility features will be treated as first-class ways to use the system.

### Tools for everyday work

The EL app family will grow around clear, useful workflows, including:

- **EL Notepad** for quick notes and plain text
- **EL Word** for writing and document creation
- **EL Excel** for calculations and data organization
- **EL PowerPoint** for presentations and storytelling
- **Files, Calendar, Settings, and other essentials** for managing daily work

### An assistant on your terms

**EL Assistant** will help people find information, work with EL apps, and complete supported tasks. Its permissions will be understandable and granular. Microphone, camera, screen access, connected services, and system actions will remain under the user’s control, with clear indicators and an easy way to stop or revoke access.

### A space to create and explore

Creative tools will support visual concepts, 3D exploration, and hologram-style presentations. Generated concepts will be clearly presented as creative material—not as tested, manufactured, or engineering-validated products.

### Built-in research and verification apps

EL gaze will include native apps for flight and public-audio data, wireless and map research, image matching and metadata inspection, media analysis, web archives, site privacy review, URL inspection, and defensive cloud monitoring. The apps will ship as part of EL gaze; network-backed information will require connectivity and clear, user-controlled data handling.

### Privacy and trust built in

EL gaze will aim to keep personal content on the device by default. Settings will explain what each capability can access, when it is active, and how to turn it off. Sensitive actions will require clear consent and appropriate confirmation.

## Design principles

- **Human-centered:** make common tasks clear, comfortable, and accessible.
- **EL-first:** give the platform a consistent identity across desktop, apps, and services.
- **Private by default:** minimize collection and make data handling easy to understand.
- **User-directed:** keep permissions, automation, and system changes under informed user control.
- **Creative and practical:** balance expressive ideas with dependable everyday tools.
- **Transparent:** communicate capabilities and limitations plainly.

## What works today

**EL Assistant · Local Help** is now a working offline help experience in the shell. It answers a bounded set of questions about EL gaze apps, setup, terminal tools, and current capability status using a local knowledge table. It makes no network requests and cannot run commands or access devices. This is a first assistant capability, not a generative AI model, voice assistant, or connected-service integration.

The current Debian live-image build also includes desktop and application-menu launchers for **EL Terminal** and **EL gaze Setup**, plus a native `el-gaze` command. For local model inference, install Ollama and download a supported model yourself. Launch EL gaze from its desktop launcher to use the Assistant window's opt-in local-model connection, or run `el-gaze assistant status`, `el-gaze assistant chat` for an interactive terminal conversation, or `el-gaze assistant ask "your question"`. The loopback-only shell bridge and terminal command send requests only to Ollama at `127.0.0.1:11434`; neither falls back to a cloud service. The default model name is `qwen3.5:2b`; select another downloaded model with `--model`. The assistant command cannot execute shell commands. The assistant window also offers opt-in browser voice input/output, with a consent prompt because speech services may process audio or text outside EL gaze. The runtime and model are not bundled or installed automatically.

In EL Terminal, run `el-gaze setup` for an interactive review-and-install menu, or `el-gaze setup list` to see bundle contents and package status directly. Run `el-gaze doctor` for a read-only check of OS, architecture, memory, free disk, and baseline desktop packages. To install a reviewed bundle, run `el-gaze setup install security-basics` or `el-gaze setup install research-local`; the command shows the exact Debian packages, asks for confirmation, and invokes apt. Nothing is installed automatically. **EL Calendar** stores events locally in this browser and exports them as an ICS file; it has no cloud sync or reminder service. Settings can export/restore a versioned JSON backup of selected localStorage app data; the backup is unencrypted and excludes the IndexedDB Files vault. **EL Files · Local Vault** imports only files you explicitly choose into IndexedDB, then lets you download or remove those stored copies; it does not browse the whole disk or overwrite originals. **EL Word, EL Excel, and EL PowerPoint** can export basic DOCX, XLSX, and PPTX files using a local dependency-free OOXML writer; import, advanced formatting, rich media, and broad compatibility remain unimplemented and the generated PPTX still needs desktop-office validation. **EL PowerPoint · Text Deck** also exports a standalone HTML deck. The EL Research Suite includes local browser tools: **EL Metadata Inspector** reads common EXIF fields and can export a re-encoded copy without embedded metadata; **EL Image Forensics** reports file/image characteristics and a SHA-256 digest; **EL Image Match** compares two local images with a difference hash; and **EL Privacy Audit** checks a saved HTML file for external origins, remote scripts, forms, inline handlers, and a few tracking-host hints. Files stay in the browser and are not uploaded. **EL Archive Search** queries public Wayback captures only after explicit consent to send the entered URL to Internet Archive. **EL Map Query** searches public OpenStreetMap place data only after consent to send the query text to Nominatim and displays attribution; it does not render an interactive map. The results are limited technical indicators—not proof of identity, authenticity, edits, or origin. For terminal workflows, install the optional research bundle and run `el-gaze research metadata /path/to/image.jpg` to print ExifTool metadata as JSON. `--yes` is available only when the user deliberately supplies it on the install command.

**EL Hologram Studio** is a working local concept viewer/exporter: it creates a four-panel animated hologram-style visual and downloads a standalone HTML concept. This is a screen simulation only; it cannot create a true free-space hologram, calibrate specialized hardware, or validate an engineering design.

The image build recipe now bundles the two user-selected MIT-licensed upstream applications with explicit installation actions in **EL gaze Setup**: run `el-gaze setup list`, then `el-gaze setup install javis-os` or `el-gaze setup install jarvis-voice`. Javis OS installs to a per-user Python environment and a loopback-only, login-required systemd user service at `http://127.0.0.1:7777`; its upstream install-count ping is disabled and no model provider, CLI agent, or credentials are installed. Connect a provider yourself before using its AI workforce features, and review its tool permissions because configured agents may run tools as the logged-in user. Jarvis Desktop Assistant installs into a per-user environment, supports `el-gaze jarvis --text` and `el-gaze jarvis --lang fr`, and prompts for explicit consent before voice mode; upstream speech recognition sends microphone audio to Google's Web Speech service. Its power actions ask for confirmation. Both apps are bundled in the image recipe, but the image has not yet been rebuilt or boot-verified with them. Upstream snapshots and commit/license details are recorded in `docs/jarvis-source-review.md`.

The initial defensive-security bundle installs common terminal commands (Nmap, WhatWeb, Nikto, SQLmap, Gobuster, ffuf, John, Hashcat, tcpdump, TShark, and Netcat). It is a useful starting terminal toolset, **not** a port of MasterPeon's full 30-tool application. It does not start scans or services. Use the tools only on systems you own or are explicitly authorized to test. The Research Suite now has consent-gated code paths for ADSB.lol, Overpass/Nominatim, WiGLE, Wayback, Shodan, URLScan.io, TinEye, and scoped GrayHatWarfare metadata search, plus local image/metadata/privacy analysis. Some catalog features use official-site handoffs (Broadcastify, Jimpl, Blacklight, CanaryTokens) rather than native provider APIs. Provider responses have been tested with mocks; live access, keys, quotas, licensing, and VM packaging are not yet verified. Provider keys remain separately user-configured.

## Known limitations

This is an early Debian live-image build, not yet a supported production installer or general-purpose release. Research Suite capabilities vary: some have native adapters or local tools, while several are external-site handoffs or still need provider credentials. Automated provider tests use mocked responses; no real API-key verification or VM-image boot test has been completed. The setup command now lists optional OpenUltron, Javis OS, Jarvis Desktop Voice Assistant, Chrome, and Flatpak bundles. OpenUltron's Apache-2.0 source is vendored with an opt-in per-user installer/launcher for its CLI, voice, browser, and HUD extras; installation and feature parity remain untested. Its Windows-only orb/Pilot controls are not available on the Linux target. MasterPeon source is vendored with payment and signup removed and its authenticated terminal router restored; service packaging and execution remain unverified. No optional bundle is installed until the user explicitly runs the install command.

## Building toward the vision

EL gaze is being developed in stages. The live image provides a real Debian desktop foundation and an explicitly invoked native package setup utility. The longer path still includes a cohesive desktop, dependable apps, well-defined system services, accessible controls, and a reliable update and recovery experience. Features will be introduced as they are implemented, tested, and ready to use.

## Project structure

- `apps/` — EL gaze desktop and application experiences
- `assets/` — visual identity and interface assets
- `docs/` — product, architecture, privacy, and development plans
- `image/` — platform image configuration
- `scripts/` — development and build utilities
- `tests/` — automated checks for the project

## Contributing

Help shape EL gaze through thoughtful design, implementation, testing, and documentation. Contributions should support accessibility, privacy, security, and a consistent experience across the platform.
