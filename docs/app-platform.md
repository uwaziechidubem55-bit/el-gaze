# EL gaze app platform

## Current shell

The browser shell in `apps/shell/index.html` presents the EL gaze desktop, app registry, Start panel, local search, and starter tools. Local search runs on-device. No search API or telemetry is used. It is a development experience and does not grant native access to the host computer.

## App lifecycle

Future apps should be discoverable, launchable, and removable through EL gaze. Each app should expose its name, purpose, availability, data behavior, and required permissions. The interface must distinguish available features from previews and planned work.

## Data and permissions

- Store content locally by default and explain where it is stored.
- Ask before accessing files, camera, microphone, screen, accounts, or network services.
- Show active access and provide a clear way to revoke it or stop the feature.
- Route system changes through typed, permission-checked operations rather than arbitrary commands.
- Keep privileged or potentially destructive actions isolated and explicitly confirmed.

## Current limits

The browser build has no native permission broker, live assistant service, native file manager, or package installer. Its apps operate within browser capabilities and must not imply otherwise.
