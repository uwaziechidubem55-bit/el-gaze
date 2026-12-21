# EL gaze app platform

## Current shell and native support

The browser shell in `apps/shell/index.html` presents the EL gaze desktop, app registry, Start panel, local action search, and browser-capability apps. No search API or telemetry is used by local search; queries stay on-device. It includes a local text-slide editor, calendar, selected-file IndexedDB vault, local metadata/image/privacy tools, and consent-gated provider actions. Current provider code paths include ADSB.lol, Nominatim/Overpass, WiGLE, Wayback, Shodan, URLScan.io, TinEye (public image URL), and bucket-scoped GrayHatWarfare metadata search. Broadcastify, Jimpl, Blacklight, and CanaryTokens use explicit official-site handoffs rather than native service APIs. API tests use mocked responses; live provider access is unverified. Office applications support basic DOCX/XLSX/PPTX export through the in-repository OOXML writer; imports and broad office compatibility remain unimplemented.

The Debian image configuration includes an `el-gaze` terminal utility, interactive optional-package setup, read-only doctor check, local metadata command, local Ollama CLI, and a loopback shell service. The shell's model-chat connection is opt-in and routes only to a local Ollama service. Ollama and downloaded models are not bundled.

## App lifecycle

Future apps should be discoverable, launchable, and removable through EL gaze. Each app should expose its name, purpose, availability, data behavior, and required permissions. The interface must distinguish available features from previews and planned work.

## Data and permissions

- Store content locally by default and explain where it is stored.
- Ask before accessing files, camera, microphone, screen, accounts, or network services.
- Show active access and provide a clear way to revoke it or stop the feature.
- Route system changes through typed, permission-checked operations rather than arbitrary commands.
- Keep privileged or potentially destructive actions isolated and explicitly confirmed.

## Current limits

Browser storage is scoped to the app origin and is not full-disk file management. Speech features use browser/system APIs and may involve external speech providers after confirmation. Wayback and Nominatim queries disclose user-entered URLs or search text only after explicit user consent. Local image and privacy audits are heuristic and do not establish authenticity or legal conclusions.

Research limitations: ADSB.lol returns a bounded aircraft list but has no map view; Overpass is a named-feature search around a geocoded place rather than a full Overpass QL editor; WiGLE results are list-based and require user credentials; TinEye searches a public image URL and may consume paid credits; GrayHatWarfare is limited to one user-scoped bucket and metadata only. Broadcastify, Jimpl, Blacklight, and CanaryTokens are external handoffs; no EL gaze API adapter exists for those services. Forensically-style local analysis includes JPEG difference, edges, residuals, coarse repeated-patch candidates, metadata, and pair comparison, but is heuristic and not a full parity port. All remote adapters need live-provider verification with credentials/quotas. OpenUltron is vendored with an optional source-based installer and GUI launcher; Linux/Windows feature parity is incomplete and untested. MasterPeon source is vendored with payment/sign-up removed and its authenticated terminal router mounted; tool runtime, packaging, and VM deployment remain unverified. The OS image still requires a Linux VM build and boot/recovery testing.
