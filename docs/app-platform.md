# EL gaze app platform — prototype direction

## What the prototype proves

`apps/shell/index.html` demonstrates a local shell with a small app registry: Gaze Search, Web Browser handoff, EL Notepad, EL Writer, EL Sheets, Calculator, OpenUltron AI entry point, Files & Spaces, Wallpaper Studio, App Center, Calendar & Clock, Terminal, App Foundry, Focus Workspace, Security Lab, and System Settings. The clean desktop has a centered identity mark, changeable wallpaper, and icon taskbar; the Horizon App Shelf rises from that taskbar. Some apps are functional UI demos; planned/integration-pending items are labeled and do not execute external actions.

## Gaze Search v0.1

- A local, in-memory index over built-in app descriptions, help cards, and the user's saved note.
- Token matching with title/tag/description weighting and a small relevance-ranked result set.
- Query stays in the browser for local search. No search API or telemetry is used for these local results.
- Optional web lookup explicitly opens DuckDuckGo with the query after user action. This is a real existing web search engine, not a self-hosted crawler or a claim of a complete independent web index; the query leaves the device for that external search.
- Future search work: local document indexing with consent, a pluggable web search provider, and only later a separately operated crawler/index if the project has the infrastructure and legal basis for it.

## App modules — future design

OpenUltron and Master-peon are required built-in EL gaze capabilities by owner direction; they are not excluded or relegated to third-party downloads. OpenUltron is a first-party assistant surface with granular consent for microphone, screen, network/cloud, and computer-control functions. Master-peon is a built-in Security Lab: tools ship available as part of the OS, but each run occurs in an isolated Kali/container/VM workspace with explicit authorization and target scope, user approval for high-impact actions, bounded resources, secret-safe audit logs, and a stop control. Preinstalled does not mean automatically active or privileged. A future app catalog should use declarative manifests rather than arbitrary scripts running with desktop privileges. Each module should declare:

- ID, name, version, publisher, compatibility range, and cryptographic package signature.
- Requested permissions and data flows, with least privilege and user-visible approval.
- Entry points, update channel, rollback behavior, and a complete uninstall action.
- Whether it works offline and what services it contacts.

The OS permission broker should mediate sensitive capabilities such as microphone, camera, screen capture, filesystem access, network access, device control, and automation. A user should be able to revoke those permissions and inspect activity. In the prototype, no app package installation or privileged capability exists.

## Suggested future app categories

- Accessible communication and personal productivity.
- Local-first files, notes, knowledge library, and creative tools.
- Device health, backups, and recovery.
- OpenUltron assistant integration, only after a platform and privacy audit.
- Isolated authorized security-lab workflows, never enabled globally by default.
