# EL gaze live-image scaffold (experimental)

This folder contains an early Debian Live image recipe for **x86-64 disposable-VM evaluation only**. It installs a normal XFCE desktop with a prototype launcher entry, browser, terminal, notes editor, office apps, and common system utilities. It does not replace the host OS and is not a release installer.

## Current status

- Build recipe: `scripts/build-vm-image.sh`
- Package set: `live/config/package-lists/el-gaze.list.chroot`
- EL gaze shell and assets are staged under `/opt/el-gaze` in the image.
- The prototype is opened manually from the desktop/menu; it is not configured as the login shell or auto-started.
- The prototype's Settings, assistant, microphone, camera, terminal bridge, native permission broker, and upstream integrations are not implemented as native services. UI labels remain explicit about unavailable behavior.
- ARM64, secure-boot signing, installer, updates, rollback, encryption, accessibility certification, and recovery testing are not provided by this scaffold.

## Build requirements

Use a **disposable Debian 13 amd64 VM** with network access to Debian's signed package repositories, at least 4 CPU cores, 8 GB RAM, and 25 GB free disk. Install Debian `live-build` and `sudo` inside that VM, clone/copy this project there, then run:

```sh
./scripts/build-vm-image.sh
```

The script refuses non-Linux/non-amd64 hosts and outputs only under the project `build/` directory. It prints a checksum for the generated experimental ISO. Do not boot it on physical hardware as an installer or write it to an internal disk. First boot as a disposable live VM with a snapshot, test networking, audio, apps, shutdown, and recovery, then record issues.

This recipe was **not built or booted** in the current workspace: `live-build` and QEMU are absent, and this environment is an unprivileged account. It cannot currently produce a verified ISO here. Do not use an artifact from this recipe to replace a working OS until all completion-plan gates pass.
