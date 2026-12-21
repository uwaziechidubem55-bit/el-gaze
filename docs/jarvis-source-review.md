# Javis OS and Jarvis Desktop Voice Assistant — source review

This records the active native integration work and source attribution; it is not a roadmap entry. The upstream source snapshots are stored under `vendor/` and included by the Debian image build recipe. The EL gaze Setup install actions, launch commands, desktop menu entries, and shell app listings are implemented; the image still needs rebuilding and boot/hardware verification.

## 1. Javis OS

- Upstream: https://github.com/blogminhquy/javis-os
- Snapshot commit: `1bd805c67b153ee62ca3f91dd7e57c501f9ac31c`
- License: MIT (upstream `LICENSE` retained at `vendor/javis-os/LICENSE`)
- What it is: a self-hosted FastAPI/JavaScript AI workforce and second-brain application, not a Linux operating system. The repository describes multiple model engines, MCP tools, plugins, a persistent brain, background jobs, and a dashboard.
- Material integration constraints: its provider engines require separate model accounts or local runtime setup; its own deployment docs warn that some engines can have extensive machine access. Its privacy policy describes an install-count ping enabled by default upstream. EL gaze must not silently enable telemetry, expose a privileged dashboard, or execute model-proposed system actions. Any integration must default to local-only/no external providers and use EL gaze's explicit permission/confirmation boundary.
- EL gaze/workspace status: source snapshot and Python dependencies installed in an isolated vendor virtual environment; Javis dashboard is running in the workspace preview on port 7777 with login required. The temporary runtime state is under `/tmp`, and `install_ping` is explicitly disabled. No model provider is configured, so the dashboard can be explored but AI chat/workforce jobs are not available until a provider is connected. This is a sandbox run, not yet an EL gaze image integration.

## 2. Jarvis Desktop Voice Assistant

- Upstream: https://github.com/kishanrajput23/Jarvis-Desktop-Voice-Assistant
- Snapshot commit: `27821fc5ea44d269caa2112180013cd58f5f1aff`
- License: MIT (upstream `LICENSE` retained at `vendor/jarvis-desktop-voice-assistant/LICENSE`)
- What it is: a Python desktop voice assistant with English/French support, time/date, Wikipedia, web search/open, local music, screenshots, jokes, notes, rename, and shutdown/restart commands.
- Material integration constraints: the upstream requirements include PyAudio, SpeechRecognition, pyttsx3, PyAutoGUI, Wikipedia, and pyjokes. Upstream documentation says speech recognition uses Google's Web Speech API; microphone audio and Wikipedia queries therefore leave the device when those features are used. Screenshot and power-management actions require native OS/device access; shutdown/restart require an explicit confirmation flow and must not be callable from an untrusted model response.
- EL gaze/workspace status: non-audio Python requirements installed in the vendor virtual environment. The upstream text command handlers were exercised for time, date, joke, help, and exit. Full upstream startup failed because `pyttsx3` has no eSpeak/eSpeak-NG system library here; the complete requirements also fail to build PyAudio because `portaudio.h`/PortAudio development files are absent. This sandbox has no microphone/audio device. Voice and audio playback are therefore not running; install the OS audio dependencies and test on a real EL gaze Linux machine before claiming voice support. This is not yet an EL gaze image integration.

## Implementation rule

These are real upstream projects and should be treated as concrete integration requirements, not speculative roadmap cards. EL gaze will integrate or reimplement reviewed capabilities as native, installed components with visible install/dependency actions, explicit external-service disclosure, and confirmed privileged actions. Keeping upstream snapshots in `vendor/` is provenance and source availability only; it is not itself a working integration. Do not push these sources or any derived implementation without the user's prior approval of exact files/features.
