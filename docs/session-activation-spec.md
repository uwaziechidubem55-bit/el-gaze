# EL gaze session and assistant controls

## Session states

EL gaze should provide clear awake, locked, sleeping, and resumed states. The user must be able to see the current state and choose when to resume. The browser-shell presentation is not a native operating-system lock or sleep function.

## Assistant activation

EL Assistant is planned. Microphone, camera, screen, identity, network, and desktop-control capabilities must remain off until separately and explicitly enabled. Show active permissions and provide immediate stop and revocation controls.

A spoken wake phrase, if introduced, is only a request to open the assistant experience. It does not grant camera access, identify a person, authorize a system action, or permit arbitrary commands.

## Action handling

Future assistant actions should use a capability registry and a permission broker. Show the requested action, target, and likely effect before consequential changes. Require explicit confirmation for sensitive or destructive actions, and provide a reliable cancellation path.

## Privacy and reliability

Explain what data is processed and where it goes before enabling a connected service. Keep local processing as the default where feasible. Do not present generated responses as verified facts or generated concepts as validated physical products.
