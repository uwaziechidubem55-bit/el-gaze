# Upstream licensing and attribution review

Based on the public repository pages reviewed on 2026-12-20:

- **OpenUltron** identifies its license as Apache License 2.0.
- **Master-peon** identifies its license as GNU GPL version 3 and links to an authorized-use safety notice.

This is an initial README-level observation, not a legal opinion or a substitute for auditing every file and dependency. Before copying or modifying any source:

1. Inspect the complete license files, notices, submodules, vendored code, and dependency licenses at the exact commit to be used.
2. Preserve copyright, attribution, and license text.
3. Assess whether combining or distributing components creates a derivative/combined work and what obligations follow. GPLv3 obligations may govern distribution of a combined derivative; Apache-2.0 code is generally compatible with GPLv3, but the complete implementation must be reviewed.
4. Keep components as separate processes/containers only where the actual design and law support that boundary; do not use separation as a way to evade license obligations.
5. Record source URLs, commit hashes, changes, and notices in a third-party inventory before release.

No upstream source code has been copied into this starter repository.

## First-pass integration findings (2026-12-20)

The owner requires both OpenUltron and MasterPeon to be built-in EL gaze OS capabilities. This is a product requirement, not yet permission to copy source or redistribute every upstream dependency.

- OpenUltron's repository identifies Apache-2.0. Its README credits/builds on OpenJarvis and lists a large optional dependency surface (voice, model providers, local models, browser/desktop control, Telegram, email/calendar). Audit these and all assets/dependencies at a pinned commit; preserve notices and supply applicable source/license materials.
- MasterPeon's repository identifies GPL-3.0 and its third-party license inventory reports varied licenses, including GPLv2, GPLv3, AGPLv3, permissive packages, and Burp Suite Community under a proprietary EULA marked not for redistribution. Tool capabilities must be built into EL gaze, but image bundling/redistribution of every named binary is a separate question. Verify a complete upstream LICENSE file and each tool's current terms before distribution; obtain qualified legal review.
- The feature inventory and first source-level risk review are recorded in `docs/upstream-feature-inventory.md`. Audit snapshots resolved on 2026-12-20: OpenUltron `3fd7ad9bf5674bc1758ddd3f2faf1a9da2704c50`; MasterPeon `723b4902ff7be1fd227d3f23b535faf26d390775`. These are immutable review references, not approved product dependency pins. The review is only a selected-file static pass, not a complete license or security audit. Inspect all source/routes and transitive dependency trees, verify upstream notices/model/assets, generate an SBOM, and resolve per-tool distribution obligations before building or publishing an image.
